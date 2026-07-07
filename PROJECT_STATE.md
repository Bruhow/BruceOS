# BruceOS Project State

Snapshot date: 2026-07-07

## Current Milestone

One-command offline test runner.

## Current Issue

GitHub Issue #17: Add one-command offline test runner.

## Latest Production Commit

`30b3029` - Build BruceOS project knowledge base.

## Waiting On Bruce

- Run live `borun` with credentialed Bitunix environment.
- Run `botrun` with Telegram credentials when ready.
- Provide observed Bitunix mobile account activity for a known America/Chicago day to validate deposits, withdrawals, and transfers.
- Decide when Tax/account activity evidence is strong enough to promote into the authoritative ledger.

## Waiting On Codex

- Finish Issue #17 and comment with files changed, checks run, commit SHA, limitations, and next recommendation.
- Keep docs current when priorities change.
- Continue implementing GitHub issues in small audited steps.

## Known Blockers

- Bitunix Tax/account activity access has returned `OPEN_API_KEY_NO_AUTHORITY` in prior diagnostics.
- Deposits, withdrawals, transfers, bonuses, rebates, and adjustments are not yet authoritative.
- Starting balance cannot be externally verified until account-flow records are trusted.
- CI workflow for offline tests is not yet present.
- Runtime environment setup is still manual.

## Next Planned Issue

Add a basic GitHub Actions CI workflow for offline tests if Issue #17 adds only the local runner.

## Current Production Capabilities

- Bitunix futures account check.
- Recent trade-fill diagnostic storage.
- Paginated incremental History Positions import.
- SQLite ledger for settled P&L, fees, and funding.
- Accounting reports for standard periods.
- One-shot Telegram P&L report.
- Offline accounting and Telegram formatting tests.
- One-command offline test runner pending Issue #17 completion.

## Current Technical Debt

- Runtime environment setup is still manual.
- CI is not wired up for offline tests.
- Withdrawals remain unavailable in Telegram reports.
- Tax/account activity import remains diagnostic.
