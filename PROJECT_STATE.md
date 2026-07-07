# BruceOS Project State

Snapshot date: 2026-07-07

## Current Milestone

Startup diagnostics.

## Current Issue

GitHub Issue #19: Improve startup diagnostics.

## Latest Production Commit

`ef152d9` - Add offline test CI workflow.

## Waiting On Bruce

- Run live `borun` with Bitunix setup when ready.
- Run `botrun` with Telegram setup when ready.
- Provide observed Bitunix mobile account activity for a known America/Chicago day to validate deposits, withdrawals, and transfers.
- Decide when account activity evidence is strong enough to promote into the authoritative ledger.

## Waiting On Codex

- Finish Issue #19 and comment with files changed, checks run, commit SHA, limitations, and next recommendation.
- Keep docs current when priorities change.
- Continue implementing GitHub issues in small audited steps.

## Known Blockers

- Bitunix account activity access has returned `OPEN_API_KEY_NO_AUTHORITY` in prior diagnostics.
- Deposits, withdrawals, transfers, bonuses, rebates, and adjustments are not yet authoritative.
- Starting balance cannot be externally verified until account-flow records are trusted.
- Runtime environment setup is still manual.

## Next Planned Issue

Improve installation and first-run setup after diagnostics are clearer.

## Current Production Capabilities

- Bitunix futures account check.
- Recent trade-fill diagnostic storage.
- Paginated incremental History Positions import.
- SQLite ledger for settled P&L, fees, and funding.
- Accounting reports for standard periods.
- One-shot Telegram P&L report.
- Offline accounting and Telegram formatting tests.
- One-command offline test runner.
- Basic GitHub Actions CI workflow for offline tests.
- Startup diagnostics pending Issue #19 completion.

## Current Technical Debt

- Runtime environment setup is still manual.
- Installation and first-run setup are still manual.
- Withdrawals remain unavailable in Telegram reports.
- Tax/account activity import remains diagnostic.
