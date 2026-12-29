# skills

[![release](https://img.shields.io/github/v/release/j4mesim/skills.svg)](https://github.com/j4mesim/skills/releases)
[![license](https://img.shields.io/github/license/j4mesim/skills.svg)](LICENSE)
[![CI](https://github.com/j4mesim/skills/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/j4mesim/skills/actions/workflows/ci.yml?query=branch%3Amain)

Portable engineering style, rules, and agent skills (language style, architecture, infrastructure, review workflow). Intended to be public — no personal machines, private paths, or company-specific details.

## Limitations

- **One person's preferences**, not a standard. Expect to disagree with some of it.
- **Written with AI agents**, and not every line has been reviewed.
- **MongoDB and Redis** notes are largely unreviewed.
- **Go and architecture get most of the detail.** Other languages and tools get much less.
- **CI checks that references resolve**, not that the advice is right or that an agent follows it.

## Layout

- **`AGENTS.md`** — portable working rules (communication, git & pull requests, working preferences).
- **`kb/`** — the actual knowledge base (pure markdown, durable and validated, no agent-vendor ceremony).
- **`agents/skills/`** — thin keyword-triggered pointers (`<name>/SKILL.md` frontmatter → reads `kb/<name>` through a relative symlink in the skill's folder, so a skill works wherever the repo is cloned and however the folder is linked in).
- **`agents/rules/`** — thin path-triggered pointers (file globs → reads `kb/<name>`, by a path relative to the rule file).

All actual content lives in `kb/`. `agents/skills/` and `agents/rules/` exist only to trigger loading the right topic at the right
time.

## Checking references

```sh
uv run scripts/check_references.py
```

- Needs [uv](https://docs.astral.sh/uv/). CI runs the same command on every PR.
- Fails on a broken symlink, Markdown link, heading link, file name, skill name or quoted section name, and on a skill or
  rule that points at nothing.
- Doesn't check web links, or paths that describe other repos (`k8s/templates/`).
- A new hyphenated name in backticks must be a skill, or be listed in the script's `NOT_SKILLS`.
