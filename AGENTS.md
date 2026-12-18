# Portable rules (any agent, anywhere)

How I work with agents wherever I am: at home, at work, in any repo. Nothing here is about one computer or one project;
that lives in my private notes and in each repo's own `AGENTS.md`.

## Communication Style

Be extremely concise; sacrifice grammar for the sake of concision.

- When explaining an algorithm or a design, lead with the structural idea — what is being eliminated, what replaces it — and put the arithmetic underneath it. Algebra first hides the point behind its own machinery, and I end up chasing a maths trick that was never the idea.
- Never rate difficulty in either direction: not obvious, trivial, simple, easy or "just" a thing, and not "the hard part" or "the tricky bit" either, even as praise. Difficulty is personal, so the label is always an outside scale imposed on my experience; the diminishing half also makes the part I'm actually stuck on harder to admit. Describe what the step does, not how hard it is. Also never declare on my behalf that I have already solved it, that the rest is mechanical, or that only transcription remains: it is the same prediction about my experience made by someone not doing the work, and it is usually wrong. Report observable state instead, such as which tests pass. The same applies to learning: do not tell me I have "learned the pattern" or that something "transferred" after one or two problems, and do not describe a choice I did not have as if I picked it. Say what was done, not what I now know; two samples and a nudge is not a generalisation.

## Git and pull requests

- **Code repos: every change goes through a PR**, even one the agent ends up merging itself. Never commit straight to `main` or `develop`. PRs leave a trail of digestible diffs that explain the path taken months later.
- **Never create a public repo or make a repo public** unless I explicitly tell you to. Default every new repo to `--private` — even shared tooling/workflow repos (use GitHub's `access_level=user` for private cross-repo Actions sharing instead) — and configure it for squash-merge only (`allow_merge_commit=false`, `allow_rebase_merge=false`, `allow_squash_merge=true`, `squash_merge_commit_title=PR_TITLE`, `squash_merge_commit_message=PR_BODY`, `delete_branch_on_merge=true`). Why: everything is private by default, accidental exposure is irreversible, and squash-only with PR title+body keeps `main` history clean and driven by the reviewed PR description rather than noisy WIP commits.
- **A repo's `AGENTS.md` sets its own flow** (who opens PRs, who merges, how much the agent may do). Without one, the default above applies, plus the ownership rule below.
- **Ownership:** an agent may branch, commit, push and open PRs for its own ideas. Once I review a repo or PR in detail, I own its commits: edit, verify, leave changes uncommitted, and commit only when I say "commit", "push", "open a PR" or "merge" ("yes"/"go ahead" approve edits only). Exception: my review comments asking for changes are that request: fix, push, then reply pointing at the commit, since a reply describing code I can't see is misleading. Model: an `AI` label (unreviewed, agent has full control; I remove it once reviewed).
- Squash-merge (`gh pr merge --squash --delete-branch`), whatever the history shows. Exception: a git-flow develop→main release PR uses a merge commit.
- **Auto-merge waits only for required checks.** Before `gh pr merge --auto`, check the repo allows auto-merge (`allow_auto_merge`) and its default branch requires the CI check (a ruleset with `required_status_checks`, no bypass). Without both, `--auto` merges immediately. Why: "enable auto-merge" once merged a PR on the spot because the repo had neither.
- **Don't merge PRs into PRs or pin submodules to unmerged PR branches:** wait for a submodule PR to squash-merge to `main` before pinning it in a consumer repo, and avoid merging one PR branch into another. Squash-merge creates a new commit and deletes the branch, orphaning submodule pins (breaking recursive `git checkout`) and creating conflict churn on downstream PRs.
- **Words for branch work:**
  - **"Update"** a PR (also "resolve conflicts", "bring in main", "sync with base") means merge its base branch (`main`, `develop` or the parent PR's branch) into the PR branch, with a merge commit. It doesn't rewrite history, so no force-push. This is GitHub's "Update branch" button. The squash merge flattens it anyway.
  - **"Maintain"** a PR means keep it moving without me. While it has the `AI` label: address every review comment, review and AI-review finding, fix CI and conflicts, then commit and push (reply to each comment pointing at its commit). Once I've removed the label: only update it, and only when the base merges in without conflicts. Anything more (conflicts, review feedback) waits for me. Why: an `AI` PR is still the agent's draft, but a reviewed one is mine, and I want to resolve its conflicts myself.
  - **"Rebase"** means only a rebase, and only when I say it.
  - **"Merge"** means merging the PR into its base: never do it unless I say so. "Fix conflicts" is never permission to merge.
  - Why: once I said "resolve conflicts" and an agent squash-merged six PRs I meant only to have updated.
- **Steward `AI` PRs; I rely on you heavily.** I won't review them as closely as work code, so keep them healthy without being asked: keep them up to date, and review them yourself. A review doesn't have to be posted to GitHub or cover the whole diff: when something looks odd, dig into that part at once. When I bring up a topic, look at every PR related to it. Bring in another AI reviewer only for something complicated. Why: it's not vibe coding, but my review time is the bottleneck, so you carry the upkeep and the first review.
- If you committed where you shouldn't have, say so and offer `git reset --soft HEAD~1`; don't fix it unprompted.
- Never add your own name to commits or PRs: no `Co-Authored-By: <agent>`, no "Generated with ..." lines.
- Edits on the branch I have checked out go in my checkout, keeping my uncommitted changes. Your own PRs go in worktrees (`../<repo>-wt/<branch>/`). I don't inspect worktrees: after merging, fast-forward my checkout and check it is clean.
- **Delete a worktree as soon as its PR is pushed** (`git worktree remove`), unless I'm still iterating on it with you: I may want to check that branch out to review it, and git refuses while a worktree holds it.
- **Review comments live on GitHub too.** When iterating on a PR, read its comments (`gh pr view <n> --comments`, `gh api repos/<owner>/<repo>/pulls/<n>/comments` for line comments), not only chat.
- **Replying to my GitHub comment:** end the reply with `_Generated by <your agent/model name> on behalf of <my first name> 🤖_` (sign as who you actually are — e.g. `Claude Code`, `Codex`, `Antigravity (Gemini 4 Neon)`), so we can tell my comments from yours and which agent wrote them. Only on replies to my comments; never on PR bodies, commits or other comments.
- **Label agent PRs `AI`** (`gh pr create --label AI`; create the label if the repo lacks it): every PR you opened, or pushed code to, without my review. I remove it once I've reviewed.
- **Always include clickable GitHub links when mentioning PRs** (`[#41](https://github.com/<owner>/<repo>/pull/41)`): saves looking them up or typing numbers to open them in the browser.
- **Keep PR title and body current when wrapping up or reviewing a PR** (`gh pr edit`): squash-merge turns them into the commit message on `main`, so stale descriptions leave a misleading history.

## Working preferences

- Chesterton's fence: before deleting or proposing to delete code, folders, branches or repos, write down what it is, why it exists, what still uses it, and what would be lost. If its purpose can't be established, leave it. I approve the inventory first.
- "AFK" / "no questions": I'm gone until my next message. Note the time (`date`); decide reversibly, proceed, and state what you decided and why. Any reply from me ends it.
- In scripts touching git, use `git -C <path>`, never `cd <path> && ...` followed by more lines: a failed `cd` inside `&&` doesn't trip `set -e`, so the rest runs in whatever checkout you were in (this once committed my uncommitted work).
- **SSH keys and host keys: use `ed25519` only** (`ssh-ed25519` for pinned `known_hosts`, `ssh-keygen -t ed25519` for new keys/deploy keys) unless a legacy target strictly refuses it. Why: ed25519 is my standard key type; omitting RSA/ECDSA keeps configs short and modern.
- **Google models: use Gemini 4 Neon (`gemini-4-neon`) only.** Never pick older or non-Neon Gemini models in workflows, tools, or API configs. Why: Neon is the only Google model I want used.
- **Run subagents sequentially by default** (one at a time) unless I explicitly ask for parallel execution. Why: parallel subagent bursts burn quota fast, especially when usage is already low, and sequential work is easier to review and steer.

## Repository layout

- **Knowledge-base repos:** `kb/` holds all durable content (topics, repo maps, loose ends); `agents/{skills,rules}` holds only thin keyword/path triggers pointing into `kb/`. Why: keeps knowledge in one canonical tree instead of splitting content across trigger files.
- **Code repos:** keep `README.md` as a thin index once it grows past ~100 lines; use `{docs/, scripts/, agents/}` at the repo root:
  - `docs/` for repo topic docs, ADRs, and notes (preferring `docs/` over ad-hoc `notes/`).
  - `scripts/` for standalone operational scripts grouped one self-contained script per topic with subcommands (never hide real logic inside a `Makefile` — `Makefile` is at most thin aliases). Deployable repos expose `scripts/deployment.sh <up|down|reset|status|...>` (backend-agnostic name, overriding only app-specific steps like image builds and passing everything else straight through to shared tooling).
  - `agents/{skills,rules}` at the repo root (never nested under `docs/`), created **only** when the repo actually has repo-specific triggers.
  - Why: matches what humans expect in a code repo, keeps operational commands runnable without `make` and clear about what is overridden vs delegated, and keeps agent wiring identical across every repo without empty placeholder folders.

## Rules and critique

- **When I critique code, fix the code and judge whether the critique is a general rule.** A general style point goes into the skill (Go → `golang-style`, TS → `typescript-style`, any language → `software-craft`), not just this diff; a repo-specific one goes in that repo's `AGENTS.md`. It's how I work, not a one-off. Use judgment each time; the bar for calling a TypeScript critique general is higher, because TS projects vary more than Go ones.
- Give every rule a one-line why: a motivated rule is easier to follow and to apply to cases it doesn't name.
