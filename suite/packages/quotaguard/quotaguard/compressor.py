"""Deterministic tool-output compression.

When a tool output exceeds ``max_output_lines`` or ``max_output_chars`` the
full raw text is written verbatim to an artifact file and the caller gets:
first 40 lines + a one-line notice (exact omitted line/char counts and the
artifact path) + last 30 lines. Below the limit the text passes through
untouched and no file is created.

Token numbers are *estimates*, always ``ceil(chars / 4)`` over the relevant
string; field names carry the ``_est`` suffix on purpose.
"""

from __future__ import annotations

import hashlib
import os
import re
import tempfile
import unicodedata
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from .config import QuotaGuardConfig

HEAD_LINES = 40
TAIL_LINES = 30

# Char-elision whenever the char limit is exceeded: long *displayed* lines
# keep head/tail character slices around an ASCII marker instead of being
# emitted whole (single huge line, or head/tail of an output of long lines).
_LONG_LINE_CHARS = 1000
_LONG_LINE_EDGE = 500


_SURROGATE_RE = re.compile(r"[\ud800-\udfff]")


def _encode_utf8_safe(text: str) -> bytes:
    """UTF-8 bytes that always decode strictly.

    Fast path is a plain encode; only on failure (lone surrogates, which
    ``errors="replace"`` would turn into ``?``) are surrogates first mapped
    to U+FFFD REPLACEMENT CHARACTER.
    """
    try:
        return text.encode("utf-8")
    except UnicodeEncodeError:
        return _SURROGATE_RE.sub("�", text).encode("utf-8")


def estimate_tokens(text: str) -> int:
    """Explicit estimate: ceil(len(text) / 4). Empty text estimates to 0."""
    if not text:
        return 0
    return -(-len(text) // 4)


@dataclass(frozen=True)
class CompressionResult:
    output_text: str
    truncated: bool
    artifact_path: Path | None
    artifact_dir: Path
    raw_lines: int
    raw_chars: int
    omitted_lines: int
    omitted_chars: int
    raw_tokens_est: int
    compressed_tokens_est: int

    @property
    def saved_tokens_est(self) -> int:
        return self.raw_tokens_est - self.compressed_tokens_est


def _sanitize_tool_name(tool_name: str) -> str:
    name = unicodedata.normalize("NFKC", tool_name or "tool")
    # Strip every Windows filename-illegal char (\/:*?"<>|) and controls.
    name = re.sub(r"[^A-Za-z0-9._-]+", "_", name).strip("._")
    # Cap the segment so timestamp+tool+sha stays well under path limits from
    # absurd tool names (e.g. a 500-char name in a hostile payload).
    name = name[:48].strip("._")
    return name or "tool"


def _write_artifact_atomic(artifacts_dir: Path, filename: str, payload_bytes: bytes) -> Path:
    """Write via a unique temp file in the same dir + os.replace (no partial
    artifacts after a crash), choosing a ``_2``/``_3`` suffix on collision."""
    artifacts_dir.mkdir(parents=True, exist_ok=True)
    stem = filename.removesuffix(".log")
    candidate = artifacts_dir / filename
    counter = 2
    while candidate.exists():
        candidate = artifacts_dir / f"{stem}_{counter}.log"
        counter += 1
    fd, tmp_name = tempfile.mkstemp(dir=artifacts_dir, prefix=".partial-", suffix=".tmp")
    tmp_path = Path(tmp_name)
    try:
        view = memoryview(payload_bytes)
        while view:
            view = view[os.write(fd, view):]
        os.close(fd)
        fd = -1
        os.replace(tmp_path, candidate)
    except BaseException:
        if fd >= 0:
            os.close(fd)
        tmp_path.unlink(missing_ok=True)
        raise
    return candidate


def _elide_long_line(line: str) -> tuple[str, int]:
    """Return (display_line, chars_elided) for lines over the elision size."""
    if len(line) <= _LONG_LINE_CHARS:
        return line, 0
    hidden = len(line) - 2 * _LONG_LINE_EDGE
    marker = f"...[{hidden} chars omitted]..."
    return line[:_LONG_LINE_EDGE] + marker + line[-_LONG_LINE_EDGE:], hidden


def compress_output(tool_name: str, raw_output: str, config: QuotaGuardConfig) -> CompressionResult:
    artifacts_dir = config.resolved_artifacts_dir
    raw_lines_list = raw_output.splitlines()
    raw_lines = len(raw_lines_list)
    raw_chars = len(raw_output)
    raw_tokens = estimate_tokens(raw_output)

    over_lines = raw_lines > config.max_output_lines
    over_chars = raw_chars > config.max_output_chars
    if not (over_lines or over_chars):
        return CompressionResult(
            output_text=raw_output,
            truncated=False,
            artifact_path=None,
            artifact_dir=artifacts_dir,
            raw_lines=raw_lines,
            raw_chars=raw_chars,
            omitted_lines=0,
            omitted_chars=0,
            raw_tokens_est=raw_tokens,
            compressed_tokens_est=raw_tokens,
        )

    # --- save the full raw output (bytes: no newline translation; lone
    # surrogates from lossy upstream decoding become U+FFFD, never crash) ---
    raw_bytes = _encode_utf8_safe(raw_output)
    digest = hashlib.sha256(raw_bytes).hexdigest()[:8]
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    filename = f"{stamp}_{_sanitize_tool_name(tool_name)}_{digest}.log"
    artifact_path = _write_artifact_atomic(artifacts_dir, filename, raw_bytes)

    # --- build deterministic head + notice + tail over distinct lines ---
    total = raw_lines
    head_idx = list(range(min(HEAD_LINES, total)))
    tail_start = max(HEAD_LINES, total - TAIL_LINES) if total > HEAD_LINES else total
    tail_idx = list(range(tail_start, total))
    shown = set(head_idx) | set(tail_idx)
    omitted_idx = [i for i in range(total) if i not in shown]

    elided_chars = 0
    if over_chars:
        # Shrink any huge *displayed* line (covers both the <=70-lines case,
        # where no lines are omitted, and head/tail lines of a long output
        # made of long lines, which previously stayed enormous).
        display = {}
        for i in sorted(shown):
            display[i], hidden = _elide_long_line(raw_lines_list[i])
            elided_chars += hidden
    else:
        display = {i: raw_lines_list[i] for i in sorted(shown)}

    omitted_chars = sum(len(raw_lines_list[i]) for i in omitted_idx) + elided_chars
    notice = (
        f"[QuotaGuard truncated: omitted {len(omitted_idx)} lines "
        f"({omitted_chars} chars) of {total} lines ({raw_chars} chars total); "
        f"full output: {artifact_path}]"
    )
    head_set = set(head_idx)
    parts = [display[i] for i in head_idx]
    parts.append(notice)
    parts.extend(display[i] for i in tail_idx if i not in head_set)
    output_text = "\n".join(parts)

    return CompressionResult(
        output_text=output_text,
        truncated=True,
        artifact_path=artifact_path,
        artifact_dir=artifacts_dir,
        raw_lines=raw_lines,
        raw_chars=raw_chars,
        omitted_lines=len(omitted_idx),
        omitted_chars=omitted_chars,
        raw_tokens_est=raw_tokens,
        compressed_tokens_est=estimate_tokens(output_text),
    )
