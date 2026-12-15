---
name: versioning
description: "How I version builds in any repo: image tags from git state (semver release tag on a clean tagged commit, otherwise <branch>-<short sha>, plus -dirty-<hash> for uncommitted changes), releases as semver git tags, and one shared tagging script rather than per-repo Makefile logic. Use whenever building, tagging or pushing container images, writing IMAGE_TAG/version logic in a Makefile or CI, cutting a release, or choosing a version string."
---

# versioning

In this skill's folder, read `versioning.md`.
