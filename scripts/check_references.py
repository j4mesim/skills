"""Fail when a reference between this repo's files is broken.

Run: uv run scripts/check_references.py

Checked: symlinks; Markdown links and their #anchors; every `.md` file named anywhere; paths under
kb/ and agents/; skills named in backticks; quoted section names (`"Title" in `file.md``); and the
frontmatter of skills and rules. A file counts as existing only when git would commit it, so a check
that passes locally can't fail in CI because of an ignored or missing file.

Not checked: web links, and paths that describe other repos (`k8s/templates/`, `db/postgres`).
"""

import re
import subprocess
import sys
from collections.abc import Iterator
from itertools import pairwise
from pathlib import Path
from urllib.parse import unquote

import yaml
from markdown_it import MarkdownIt
from markdown_it.token import Token

# Files the notes name that live in other repos, not here.
OTHER_REPOS_FILES = {"STYLE.md"}

# Hyphenated names in backticks that aren't skills. Any other one must be a skill, so that a renamed
# or misspelled skill can't pass as a word this script doesn't know.
NOT_SKILLS = {
    "allkeys-lru",
    "border-left",
    "feat-service-1a2b3c4",
    "gemini-4-neon",
    "protoc-gen-connect-openapi",
    "shop-dev",
    "ssh-ed25519",
    "ubuntu-slim",
}

LINK = re.compile(r"\[[^\]\n]*\]\([^)\n]*\)")  # checked as a link, so its text may be a short name
MD_NAME = re.compile(r"(?<![\w./<>:-])[\w./-]*\w\.md\b")
SECTION = re.compile(r'"([^"\n]+)" in \[?`([^`\n]+\.md)`')
SKILL_WORD = re.compile(r"`([\w-]+)` skill\b")
HYPHENATED = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)+")
FRONTMATTER = re.compile(r"\A---\n(.*?)\n---\n", re.DOTALL)


class Repo:
    def __init__(self, root: Path) -> None:
        self.root = root.resolve()
        listed = subprocess.run(
            ["git", "-C", str(root), "ls-files", "-z", "-co", "--exclude-standard"],
            check=True,
            capture_output=True,
            text=True,
        ).stdout.split("\0")
        # A deleted file stays listed until the deletion is staged.
        paths = [self.root / p for p in listed if p]
        self.files = [p for p in paths if p.is_symlink() or p.exists()]
        self.known = {self.root}
        for file in self.files:
            if not file.is_symlink():
                self.known.update([file, *(d for d in file.parents if self.root in d.parents)])
        self.skills = {p.parent.name for p in self.files if p.match("agents/skills/*/SKILL.md")}

    def find(self, path: Path) -> Path | None:
        """The committed file or folder that path leads to, through any symlinks."""
        real = path.resolve()
        return real if real in self.known else None

    def show(self, path: Path) -> str:
        return str(path.relative_to(self.root))


def check(root: Path) -> list[str]:
    repo = Repo(root)
    problems: list[str] = []
    for file in repo.files:
        if file.is_symlink():
            if file.readlink().is_absolute() or repo.find(file) is None:
                problems.append(f"{repo.show(file)}: symlink to {file.readlink()}, not in the repo")
        elif file.suffix == ".md":
            problems += (f"{repo.show(file)}: {problem}" for problem in check_markdown(repo, file))
    return list(dict.fromkeys(problems))


def check_markdown(repo: Repo, file: Path) -> Iterator[str]:
    text = file.read_text()
    match = FRONTMATTER.match(text)
    body = text[match.end() :] if match else text
    tokens = list(flatten(MarkdownIt().parse(body)))
    spans = [t.content for t in tokens if t.type == "code_inline"]
    in_agents = file.is_relative_to(repo.root / "agents")

    if in_agents:
        yield from check_frontmatter(repo, file, match.group(1) if match else "")
        if not any(resolve_name(repo, file, name) for name in MD_NAME.findall(body)):
            yield "points at no file"

    for token in tokens:
        target = token.attrGet("href") or token.attrGet("src")
        if isinstance(target, str) and not re.match(r"[a-z][a-z0-9+.-]*:|//", target, re.I):
            yield from check_link(repo, file, unquote(target))

    for name in sorted(set(MD_NAME.findall(LINK.sub("", text)))):
        if name not in OTHER_REPOS_FILES and resolve_name(repo, file, name) is None:
            yield f"names {name}, which doesn't exist"

    for span in sorted(set(spans)):
        if span.startswith(("kb/", "agents/")):
            yield from check_path(repo, repo.root, span)
        elif in_agents and "/" in span and not span.endswith(".md"):
            yield from check_path(repo, file.parent, span)
        elif HYPHENATED.fullmatch(span) and span not in repo.skills | NOT_SKILLS:
            yield f"`{span}` is neither a skill nor in NOT_SKILLS (scripts/check_references.py)"

    for skill in sorted(set(SKILL_WORD.findall(body)) - repo.skills):
        if not HYPHENATED.fullmatch(skill):
            yield f"names the `{skill}` skill, which doesn't exist"

    for title, name in SECTION.findall(body):
        target_file = resolve_name(repo, file, name)
        if target_file and title not in target_file.read_text():
            yield f'names the section "{title}", which isn\'t in {name}'


def flatten(tokens: list[Token]) -> Iterator[Token]:
    for token in tokens:
        yield token
        yield from flatten(token.children or [])


def check_frontmatter(repo: Repo, file: Path, source: str) -> Iterator[str]:
    try:
        meta = yaml.safe_load(source)
    except yaml.YAMLError as error:
        yield f"frontmatter isn't valid YAML: {error}"
        return
    if not isinstance(meta, dict):
        yield "has no frontmatter"
    elif file.name == "SKILL.md":
        if meta.get("name") != file.parent.name:
            yield f"name is {meta.get('name')!r}, but its folder is {file.parent.name!r}"
        if not meta.get("description"):
            yield "has no description"
    elif file.is_relative_to(repo.root / "agents/rules") and not meta.get("paths"):
        yield "has no paths, so it never triggers"


def resolve_name(repo: Repo, file: Path, name: str) -> Path | None:
    """A name may be relative to its file or to the repo's root. A skill's description may also name
    a file in a folder the skill links to."""
    bases = [file.parent, repo.root]
    if file.name == "SKILL.md":
        bases += [entry for entry in file.parent.iterdir() if entry.is_dir()]
    return next((found for base in bases if (found := repo.find(base / name))), None)


def check_link(repo: Repo, file: Path, target: str) -> Iterator[str]:
    path, _, anchor = target.partition("#")
    base = repo.root / path.lstrip("/") if path.startswith("/") else file.parent / path
    found = repo.find(base) if path else file
    if found is None:
        yield f"links to {target}, which doesn't exist"
    elif anchor and (found.suffix != ".md" or anchor not in anchors(found)):
        yield f"links to {target}, but there is no such heading"


def anchors(file: Path) -> set[str]:
    """The ids GitHub gives a file's headings."""
    text = FRONTMATTER.sub("", file.read_text())
    tokens = MarkdownIt().parse(text)
    found: set[str] = set()
    for opening, inline in pairwise(tokens):
        if opening.type != "heading_open":
            continue
        title = "".join(t.content for t in inline.children or [])
        slug = re.sub(r"[^\w\- ]", "", title.lower()).replace(" ", "-")
        unique, count = slug, 0
        while unique in found:
            count += 1
            unique = f"{slug}-{count}"
        found.add(unique)
    return found


def check_path(repo: Repo, base: Path, path: str) -> Iterator[str]:
    """`{a,b}` means each of them; `<name>` means any, so at least one must exist."""
    for option in expand_braces(path):
        pattern = re.sub(r"<[^>]*>", "*", option).rstrip("/")
        if "*" in pattern:
            exists = any(repo.find(p) for p in base.glob(pattern))
        else:
            exists = repo.find(base / pattern) is not None
        if not exists:
            yield f"names {option}, which doesn't exist"


def expand_braces(path: str) -> list[str]:
    match = re.search(r"\{([^{}]*)\}", path)
    if not match:
        return [path]
    before, after = path[: match.start()], path[match.end() :]
    return [p for part in match[1].split(",") for p in expand_braces(before + part + after)]


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    problems = check(root)
    for problem in problems:
        print(problem, file=sys.stderr)
    print(f"{len(problems)} broken references" if problems else "Every reference resolves.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
