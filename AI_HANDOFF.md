# AI Handoff

This file tells future AI agents how to continue BruceOS without relying on prior chat history.

## Required Startup Workflow

1. Read `PROJECT_STATE.md`.
2. Read `ROADMAP.md`.
3. Read `DECISION_LOG.md`.
4. Read `BACKLOG.md`.
5. Review the latest completed GitHub issue and its completion comment.
6. Audit the current implementation before changing code.
7. Continue the roadmap with a small scoped GitHub issue.

If the user asks for GitHub issue work, fetch the issue body and comments before editing. If the issue number in chat does not match GitHub's assigned number, document the mismatch.

## How BruceOS Development Is Run

BruceOS development is issue-driven. The repository should be the authoritative memory. Chat is useful for direction and decisions, but durable conclusions belong in Markdown docs, code, tests, Git commits, and GitHub issue comments.

Each issue should have:

- Clear scope.
- Minimal implementation.
- Checks run.
- Commit pushed to `origin/main`.
- GitHub comment summarizing files changed, checks, commit SHA, limitations, and next recommendation.

## Responsibilities

### ChatGPT

- Acts as Technical Lead.
- Plans architecture.
- Writes and refines issues.
- Performs QA and review.
- Keeps scope aligned with Bruce's business goal.
- Calls out unresolved uncertainty.
- Decides when a feature is premature.

### Codex

- Implements GitHub issues.
- Reads the repo before editing.
- Uses existing patterns.
- Runs tests/checks.
- Commits changes.
- Pushes to `origin/main`.
- Comments on GitHub issues with concise completion notes.
- Does not print secrets.
- Does not commit `.env`, `.venv`, runtime databases, or local generated state.

### Bruce

- Runs local commands such as `borun` and `botrun`.
- Pastes outputs when live credentials or local environment are needed.
- Makes business decisions when evidence is ambiguous.
- Confirms external facts from Bitunix/mobile app when needed.

## Engineering Rules For Future AI

- Do not change accounting rules unless the issue explicitly requires it.
- Do not resume Tax endpoint work inside unrelated Telegram/reporting issues.
- Do not build dashboards unless explicitly prioritized.
- Do not schedule reports until one-shot reporting is reliable.
- Do not duplicate accounting logic in interfaces.
- Do not turn diagnostics into authoritative ledger entries without evidence and tests.
- Keep docs updated when priorities or decisions change.

## Current Mental Model

BruceOS is building trust in this order:

1. Import exchange data safely.
2. Store raw and normalized records.
3. Prove accounting math.
4. Report concise numbers.
5. Automate delivery.
6. Add more integrations.

When stuck, preserve evidence and write down the uncertainty. BruceOS should never depend on a future AI guessing what a previous chat meant.
