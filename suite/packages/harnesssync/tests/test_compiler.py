from __future__ import annotations

import pytest

from harnesssync.compiler import (
    GENERATED_HEADER,
    CompilerError,
    render_claude,
    render_cursor,
    render_generated,
    resolve_includes,
)


def write(root, rel, text):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def test_nested_includes_resolve_relative_to_each_file(tmp_path):
    write(tmp_path, "AGENTS.md", "# Root\n@include docs/a.md\nroot-tail\n")
    write(tmp_path, "docs/a.md", "A1\n@include shared/b.md\nA2\n")
    write(tmp_path, "docs/shared/b.md", "B1\nB2\n")
    resolved = resolve_includes(tmp_path / "AGENTS.md", tmp_path)
    assert resolved.body == "# Root\nA1\nB1\nB2\nA2\nroot-tail\n"
    names = [p.relative_to(tmp_path).as_posix() for p in resolved.source_files]
    assert names == ["AGENTS.md", "docs/a.md", "docs/shared/b.md"]


def test_quoted_and_windows_separator_includes(tmp_path):
    write(tmp_path, "AGENTS.md", '@include "docs/q.md"\n@include docs\\w.md\n')
    write(tmp_path, "docs/q.md", "quoted\n")
    write(tmp_path, "docs/w.md", "windows-sep\n")
    resolved = resolve_includes(tmp_path / "AGENTS.md", tmp_path)
    assert resolved.body == "quoted\nwindows-sep\n"


def test_diamond_include_expands_twice(tmp_path):
    write(tmp_path, "AGENTS.md", "@include a.md\n@include b.md\n")
    write(tmp_path, "a.md", "A\n@include common.md\n")
    write(tmp_path, "b.md", "B\n@include common.md\n")
    write(tmp_path, "common.md", "COMMON\n")
    body = resolve_includes(tmp_path / "AGENTS.md", tmp_path).body
    assert body.count("COMMON") == 2


def test_direct_cycle_is_reported_with_chain(tmp_path):
    write(tmp_path, "AGENTS.md", "@include AGENTS.md\n")
    with pytest.raises(CompilerError, match=r"cycle.*AGENTS\.md -> AGENTS\.md"):
        resolve_includes(tmp_path / "AGENTS.md", tmp_path)


def test_indirect_cycle_is_reported(tmp_path):
    write(tmp_path, "AGENTS.md", "@include a.md\n")
    write(tmp_path, "a.md", "@include b.md\n")
    write(tmp_path, "b.md", "@include a.md\n")
    with pytest.raises(CompilerError, match=r"a\.md -> b\.md -> a\.md"):
        resolve_includes(tmp_path / "AGENTS.md", tmp_path)


def test_path_traversal_outside_root_is_blocked(tmp_path):
    write(tmp_path, "AGENTS.md", "@include ../secret.md\n")
    with pytest.raises(CompilerError, match="escapes the repo root"):
        resolve_includes(tmp_path / "AGENTS.md", tmp_path)


def test_absolute_include_is_blocked(tmp_path):
    write(tmp_path, "AGENTS.md", "@include /etc/passwd\n")
    with pytest.raises(CompilerError, match="repo-relative"):
        resolve_includes(tmp_path / "AGENTS.md", tmp_path)


def test_missing_include_reports_directive_location(tmp_path):
    write(tmp_path, "AGENTS.md", "first\n@include missing.md\n")
    with pytest.raises(CompilerError, match=r"AGENTS\.md:2.*not found"):
        resolve_includes(tmp_path / "AGENTS.md", tmp_path)


def test_inline_include_mention_is_plain_text(tmp_path):
    write(tmp_path, "AGENTS.md", "Use `@include x.md` on its own line.\n")
    resolved = resolve_includes(tmp_path / "AGENTS.md", tmp_path)
    assert "@include x.md" in resolved.body


def test_rendering_is_deterministic_with_header_and_frontmatter(tmp_path):
    write(tmp_path, "AGENTS.md", "# T\nbody\n")
    body = resolve_includes(tmp_path / "AGENTS.md", tmp_path).body
    claude = render_claude(body)
    assert claude == render_claude(body) == render_generated(body)
    assert claude.startswith(f"<!-- {GENERATED_HEADER} -->")
    assert GENERATED_HEADER in claude

    cursor = render_cursor(body)
    assert cursor == render_cursor(body)
    lines = cursor.splitlines()
    assert lines[0] == "---"
    assert any(line.startswith("description:") for line in lines)
    assert 'globs: "**/*"' in lines
    assert "alwaysApply: true" in lines
    header_at = lines.index(f"<!-- {GENERATED_HEADER} -->")
    assert lines[header_at - 1] == "---"  # header after frontmatter, in body


def test_crlf_source_normalizes_to_lf(tmp_path):
    path = tmp_path / "AGENTS.md"
    path.write_bytes(b"# T\r\nline\r\n")
    body = resolve_includes(path, tmp_path).body
    assert "\r" not in body
    assert body == "# T\nline\n"
