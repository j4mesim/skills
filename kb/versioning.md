# Versioning

One flow for every product, whatever the repo: a build's name comes from git, and a release is a git tag.

## Releases are semver git tags

- A release is a semver tag (`1.4.0`, or `v1.4.0` where a repo already uses the prefix) on the commit that shipped. Why: the tag is the one place the version lives, so changelogs, images and deploys all read it instead of a hand-edited version file.
- Tag the commit the release PR produced on the release branch (`main`, or `main` after a git-flow merge from `develop`), and publish release notes from it.

## Image tags come from git state

Every image is tagged from the checkout it was built from:

| Checkout | Tag |
| --- | --- |
| Clean commit carrying a semver release tag | `1.4.0` (the version, without `v`) |
| Any other commit | `<branch>-<short sha>`, e.g. `feat-service-1a2b3c4` |
| Uncommitted changes, tracked or untracked | `<branch>-<short sha>-dirty-<hash of the changes>` |

- **The branch is slugged** to Docker's tag charset (lowercase `[a-z0-9_.-]`, not starting with `.` or `-`). On a detached HEAD (CI) it comes from the CI's ref (`GITHUB_HEAD_REF`, then `GITHUB_REF_NAME`). Why: a tag should say where a build came from at a glance, not only which commit.
- **Dirty builds hash their changes** (the diff plus the content of untracked files), so each different build gets its own tag and rolls the pods, and rebuilding the same changes reuses the tag. Why: a bare `-dirty` suffix would make different builds share a tag, so Kubernetes would keep running the old one.
- **A release tag on a dirty checkout is not a release**; it takes the branch form. Why: a version must mean exactly the tagged commit.
- **Exclude submodules whose pointer moves without changing the image** from the dirty check (pathspec `:!infra/cluster`). Why: bumping a tooling submodule shouldn't mint a new image.

## One script, not per-repo Makefile logic

Implement the scheme once, in the shared tooling every repo already pins (a script in the org's shared cluster or tooling repo), and call it: `IMAGE_TAG = $(shell bash <shared>/scripts/image-tag.sh . ':!<submodule>')`. Never inline the git plumbing in a Makefile or CI file. Why: a dozen `$(shell ...)` copies drift apart, and the rule only stays one rule if it has one implementation.
