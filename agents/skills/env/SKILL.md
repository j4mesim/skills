---
name: env
description: "How I load configuration from environment variables in any language: lazily per variable (on first need, then cached), each core takes a narrow interface of only the variables it uses, no defaults in the binary, optional means absent-is-fine but malformed-is-a-hard-error, one source per value (no env values or ports in k8s manifests), common.env + config.$ENV.env + SOPS/age secrets.$ENV.enc.yml loaded by one env.sh. Use whenever reading, parsing or adding environment variables or config, or wiring config into cores."
---

# env

In this skill's folder, read `env.md`.
