from __future__ import annotations

from pathlib import Path

from quotaguard.compressor import HEAD_LINES, TAIL_LINES, compress_output, estimate_tokens


def lines(n: int, prefix: str = "line") -> str:
    return "\n".join(f"{prefix} {i:04d}" for i in range(1, n + 1))


def test_below_limit_returns_intact_and_creates_no_file(small_config, tmp_path):
    raw = lines(10) + "\n"
    result = compress_output("bash", raw, small_config)
    assert result.output_text == raw
    assert result.truncated is False
    assert result.artifact_path is None
    assert result.omitted_lines == 0
    assert result.raw_tokens_est == result.compressed_tokens_est == estimate_tokens(raw)
    assert result.saved_tokens_est == 0
    assert not list(tmp_path.rglob("*.log"))


def test_empty_output_passes_through(small_config):
    result = compress_output("bash", "", small_config)
    assert result.output_text == ""
    assert result.raw_lines == 0
    assert result.raw_tokens_est == 0
    assert result.truncated is False


def test_above_line_limit_saves_artifact_and_notices_counts(small_config):
    raw = lines(500)
    result = compress_output("bash", raw, small_config)

    assert result.truncated is True
    assert result.artifact_path is not None
    assert result.artifact_path.is_file()
    assert result.artifact_path.parent == small_config.resolved_artifacts_dir
    assert result.artifact_path.read_text(encoding="utf-8") == raw  # integrity

    out_lines = result.output_text.splitlines()
    assert out_lines[0] == "line 0001"
    assert out_lines[HEAD_LINES - 1] == f"line {HEAD_LINES:04d}"
    assert out_lines[-1] == "line 0500"
    assert out_lines[-TAIL_LINES] == f"line {500 - TAIL_LINES + 1:04d}"

    expected_omitted = 500 - HEAD_LINES - TAIL_LINES
    assert result.omitted_lines == expected_omitted == 430
    notice = out_lines[HEAD_LINES]
    assert f"omitted {expected_omitted} lines" in notice
    assert f"of 500 lines ({len(raw)} chars total)" in notice
    assert str(result.artifact_path) in notice

    assert result.raw_tokens_est == estimate_tokens(raw)
    assert result.compressed_tokens_est == estimate_tokens(result.output_text)
    assert result.saved_tokens_est > 0


def test_artifact_filename_is_timestamp_tool_sha(small_config):
    result = compress_output("grep tool!", lines(200), small_config)
    name = Path(result.artifact_path).name
    # <timestamp>_grep_tool_<sha8>.log
    assert name.endswith(".log")
    assert "_grep_tool_" in name
    sha = name.rsplit("_", 1)[-1].removesuffix(".log")
    assert len(sha) == 8 and all(c in "0123456789abcdef" for c in sha)


def test_tool_name_traversal_is_sanitized_inside_artifacts(small_config, tmp_path):
    result = compress_output("../evil tool", lines(200), small_config)
    assert result.artifact_path is not None
    assert result.artifact_path.is_relative_to(small_config.resolved_artifacts_dir)
    assert ".." not in result.artifact_path.name.split("_")[1:]  # no traversal segments


def test_char_limit_with_huge_lines_elides_characters(small_config):
    raw = "\n".join("x" * 5000 for _ in range(5))  # 5 lines, 25k chars
    result = compress_output("cat", raw, small_config)
    assert result.truncated is True
    assert result.artifact_path.read_text(encoding="utf-8") == raw
    assert result.omitted_lines == 0
    assert result.omitted_chars > 0
    assert "chars omitted" in result.output_text
    assert len(result.output_text) < len(raw) // 2
    assert result.saved_tokens_est > 0


def test_estimate_tokens_is_ceil_chars_over_4():
    assert estimate_tokens("") == 0
    assert estimate_tokens("abcd") == 1
    assert estimate_tokens("abcde") == 2
    assert estimate_tokens("a" * 100) == 25
