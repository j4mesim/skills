# Blind review

A blind review gets findings that I, the author, can't see because I already believe the code is right. The reviewers
are subagents that start cold and independent, so each one forms its own view.

## Defaults

- **Reviewers: two by default, never more than three.** Each is a separate subagent started in parallel. Why: a second
  independent view catches what one misses; past three, the findings mostly repeat and cost more to reconcile than they
  add.
- **One pass by default.** Run the reviewers once, verify their findings, then fix or report. Loop only when I say so.
- **"Loop until clean" means at most five passes.** After each pass, fix the verified findings, then run a new pass
  with new reviewers. Stop when a pass finds nothing material, or after the fifth pass. Why: past that point the
  returns diminish, and the reviewers start trading style preferences rather than finding defects. I usually ask for
  this only on a heavy PR.

## What "blind" means

Each reviewer gets the same neutral brief and nothing that tilts it toward a conclusion:

- **Include:** what to review (the PR, branch or fixed point and how to see the diff), the spec or issue it answers,
  and where the repo's standards live (`AGENTS.md`, the language skill).
- **Leave out:** my opinion of the code, what I think the weak spots are, the other reviewers' findings, findings from
  earlier passes, and any story of how the change came about beyond the spec. Don't assign each reviewer a lens or
  checklist either: an unprimed reviewer decides for itself what matters.
- **Every pass is new reviewers.** A reviewer from an earlier pass has seen its own findings fixed and is anchored on
  them.

## After the pass

- **Verify every finding before acting on it** (read the code, run the case). Reviewers are confident and sometimes
  wrong. Drop what doesn't hold up, and say so.
- **Merge duplicates.** When reviewers independently found the same thing, that agreement is a signal of how serious
  it is.
- **Report findings ranked most severe first**, each with the concrete failure (inputs, state, wrong result), and what
  I did about it: fixed, or left for me with a reason.
- **Fix, don't spin up more agents for small findings.** Fixes follow the repo's ownership rules (my checkout stays
  uncommitted unless I said otherwise).

## Merge gate

Default policy for AI-assisted review and merge readiness:

- **Clear Pareto improvements** — strictly better with no downside and no product-vision trade-off (correctness fixes,
  missing webhook or edge-case handlers, obvious broken or unframed layouts with clear before/after proof) — can move
  fast once reviewed clean and green, whenever I've authorized merging that track.
- **Anything touching product vision, taste, or trade-offs** — copy, UX direction, pricing/billing presentation, or
  workflow changes — always waits for my explicit sign-off first.
- **Ongoing refactor PRs** stay open as drafts (or unreviewed) until I say they're ready to merge clean, so they don't
  burn CI or review passes mid-refactor.
