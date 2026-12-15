---
name: k8s-style
description: "How I structure Kubernetes manifests and dev cluster wiring across apps: separate secrets and config from workload/service infra per service, use ephemeral generated dev secrets via infra/cluster K8S_SECRETS (never hand-rolled per-app secrets scripts), quote substituted YAML scalars, and standard pod security/probe/rollout conventions. Use whenever writing or editing k8s/ manifests, templates, values, or cluster dev scripts."
---

# k8s-style

In this skill's folder, read `k8s-style.md`.
