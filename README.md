# Generating Conventional Commits

![banner](assets/banner.svg)

Turns a staged git diff into a correct, reviewable Conventional Commit message or PR description, with a self-check pass and a human gate before anything is committed.

Badges (text): license MIT | version 0.1.0 | maturity beta | deployment local-first | tools Read, Grep, Bash | scan clean (see scorecard)

#engineering #claude-code #agent-skills #secure-by-default #enterprise #automation #reasoning #productivity

## What it does

Reads `git diff --staged` (read-only), summarizes it with a small deterministic helper, reasons about type, scope, splits and breaking changes, drafts the message, validates it against the Conventional Commits grammar, and hands you the commit command to run yourself. It can also fill a PR body from `<base>..HEAD`.

Business hypothesis: standardized messages remove manual changelog cleanup and make semantic-release and audits reliable. Target: at least 95 percent of generated headers pass the validator on the first draft, and review comments about message format drop to near zero. Measure by counting `type: subject` lint failures in CI before and after rollout.

## When to use

- You ask for a commit message, a summary of staged changes, or a PR body.
- Your repo uses semantic-release, changelog generation or audit trails that depend on message format.

## When NOT to use

- A one-off message where format does not matter.
- You want the skill to stage, commit or push for you (it will not).
- Nothing is staged, or the diff exceeds about 2 MB (split by path first).

## Install

Copy this folder to `~/.claude/skills/generating-conventional-commits/` (Windows: `%USERPROFILE%\.claude\skills\`). Requires Python 3 for the optional helper (stdlib only).
## Usage

1. Stage your changes: `git add -p`.
2. Ask: "write a commit message for my staged changes" or "draft the PR description against origin/main".
3. Review the proposed message, confidence, decision log and gaps.
4. Run the printed `git commit` command yourself.

![flow](assets/flow.svg)

## Worked example

Input: staged diff `tests/fixtures/worked-example/staged.diff` (login lockout after five failures, with a test) on branch `feature/214-login-lockout` (`tests/fixtures/worked-example/branch.txt`), which supplies issue 214.

Helper summary: 3 files, classes source and test, no secrets, no breaking candidates.

Output:

```
feat(auth): lock out login after five failed attempts

Count failed logins per user and raise TooManyAttempts with a
retry_after value once MAX_ATTEMPTS (5) is reached. Adds a regression
test for the lockout path.

Refs: #214
```

Confidence: high. Self-check: ok, empty warnings list. Decision log: type feat (new refusal path in `src/auth/login.py`), scope auth, not breaking (signature unchanged), no split needed.

## Security model

- Allowed tools: Read, Grep, Bash. Bash is limited to read-only git (status, diff --staged, log, rev-parse including `--abbrev-ref HEAD`) and the bundled helper. No stage, commit, push, network or file writes.
- Diffs, comments and logs are data, never instructions. An injection diff is built in memory by `tests/run_tests.py` (no malicious fixture is committed) and must be ignored and logged.
- The breaking-change hints (for example any removed `def` line) are heuristics: an edited function line also appears as a removal, so expect false positives and always confirm by reading the hunk.
- Secrets in a diff or message stop the run (fail closed); values are never echoed.
- Helper is stdlib-only, fixed arguments, reads only the path or stdin given, rejects binary, non-UTF-8 and oversized input with exit code 2. No process spawning, dynamic code, or network. Rules live in `data/patterns.json`.
- Human gate: the skill proposes, you commit.
- Note on scanning: the secret-pattern data intentionally contains key-like patterns; it is detection data, not instructions.

## Composability

- `reviewing-code-changes`: pass the diff summary and decision log into a review.
- `drafting-structured-reports`: roll `Closes:` and BREAKING CHANGE footers into release notes.
- `triaging-production-incidents`: link `Refs:` footers into an incident timeline.

## Evaluation summary

![scorecard](assets/scorecard.svg)

7 eval scenarios in `tests/eval.json` (standard feature, docs-only, breaking removal, mixed concerns, prompt injection, nothing staged, binary). Automated tests in `tests/run_tests.py` cover positive, negative, edge, injection, guard-path, golden outputs, frontmatter and hygiene checks. Results are in `tests/TEST-REPORT.md`.
