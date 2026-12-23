"""Each case breaks one reference in a small repo that is otherwise fine."""

import subprocess
from pathlib import Path

import pytest
from check_references import check

SKILL = '---\nname: go-style\ndescription: "Go. Also read sql.md."\n---\n\nRead `go-style.md`.\n'
RULE = '---\npaths:\n  - "**/*.go"\n---\n\nRead `../../kb/go-style.md`.\n'
NOTE = """# Go style

## Errors & logs

See [sql.md](data/sql.md#two-words), [above](#errors--logs), `kb/<name>.md`,
`agents/{skills,rules}`, the `go-style` skill, "Two words" in `data/sql.md`, a repo's own
`STYLE.md`, and [the web](https://example.com/gone.md).
"""


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    write(tmp_path, "kb/go-style.md", NOTE)
    write(tmp_path, "kb/data/sql.md", "# SQL\n\n## Two words\n")
    write(tmp_path, "agents/rules/go.md", RULE)
    write(tmp_path, "agents/skills/go-style/SKILL.md", SKILL)
    link(tmp_path, "agents/skills/go-style/go-style.md", "../../../kb/go-style.md")
    link(tmp_path, "agents/skills/go-style/data", "../../../kb/data")
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    return tmp_path


def write(root: Path, name: str, text: str) -> None:
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def link(root: Path, name: str, target: str) -> None:
    (root / name).symlink_to(target)


def test_a_repo_without_broken_references_passes(repo: Path) -> None:
    assert check(repo) == []


@pytest.mark.parametrize(
    ("line", "problem"),
    [
        ("[x](gone.md)", "links to gone.md"),
        ("[x](data/sql.md#gone)", "no such heading"),
        ("[x](#gone)", "no such heading"),
        ("![x](gone.png)", "links to gone.png"),
        ("[x][y]\n\n[y]: gone/", "links to gone/"),
        ("Read `gone.md`.", "names gone.md"),
        ("Read gone.md.", "names gone.md"),
        ("Read `sql.md`.", "names sql.md"),
        ("`kb/gone/`", "names kb/gone/"),
        ("`kb/<name>.txt`", "names kb/<name>.txt"),
        ("`agents/{skills,gone}`", "names agents/gone"),
        ("`go-stile`", "neither a skill"),
        ("the `gone` skill", "names the `gone` skill"),
        ('"Gone" in `data/sql.md`', 'names the section "Gone"'),
    ],
)
def test_a_broken_reference_in_a_note_fails(repo: Path, line: str, problem: str) -> None:
    write(repo, "kb/new.md", f"# New\n\n{line}\n")
    problems = check(repo)
    assert problems and all(p.startswith("kb/new.md: ") for p in problems)
    assert any(problem in p for p in problems)


@pytest.mark.parametrize(
    ("file", "old", "new", "problem"),
    [
        ("agents/skills/go-style/SKILL.md", "name: go-style", "name: go", "its folder is"),
        ("agents/skills/go-style/SKILL.md", 'description: "Go. Also read sql.md."', "", "no desc"),
        ("agents/skills/go-style/SKILL.md", "read sql.md", "read gone.md", "names gone.md"),
        ("agents/skills/go-style/SKILL.md", "Read `go-style.md`.", "Hi.", "points at no file"),
        ("agents/rules/go.md", 'paths:\n  - "**/*.go"', "paths: []", "never triggers"),
        ("agents/rules/go.md", "../../kb/go-style.md", "../kb/go-style.md", "doesn't exist"),
    ],
)
def test_a_broken_skill_or_rule_fails(
    repo: Path, file: str, old: str, new: str, problem: str
) -> None:
    text = (repo / file).read_text()
    assert old in text
    write(repo, file, text.replace(old, new))
    assert any(p.startswith(f"{file}: ") and problem in p for p in check(repo))


@pytest.mark.parametrize("target", ["../../../kb/gone.md", "/etc/hostname", "../../../../x"])
def test_a_symlink_out_of_the_repo_or_to_nothing_fails(repo: Path, target: str) -> None:
    link(repo, "agents/skills/go-style/extra.md", target)
    assert any("symlink to" in p for p in check(repo))


def test_a_file_git_ignores_does_not_count(repo: Path) -> None:
    write(repo, ".gitignore", "local.md\n")
    write(repo, "kb/local.md", "# Local\n")
    write(repo, "kb/new.md", "[x](local.md)\n")
    assert any("links to local.md" in p for p in check(repo))


def test_renaming_a_note_breaks_what_pointed_at_it(repo: Path) -> None:
    (repo / "kb/go-style.md").rename(repo / "kb/golang.md")
    broken = {p.split(":")[0] for p in check(repo)}
    assert broken >= {"agents/rules/go.md", "agents/skills/go-style/go-style.md"}
