# BruceOS Project State

Snapshot date: 2026-07-07

## Current Milestone

Installation and first-run setup.

## Current Issue

GitHub Issue #20: Improve installation and first-run setup.

## Latest Production Commit

`15f3172` - Improve startup diagnostics.

## Waiting On Bruce

- Run live `borun` with Bitunix setup when ready.
- Run `botrun` with Telegram setup when ready.
- Provide observed Bitunix mobile account activity for a known America/Chicago day to validate deposits, withdrawals, and transfers.
- Decide when account activity evidence is strong enough to promote into the authoritative ledger.

## Waiting On Codex

- Finish Issue #20 and comment with files changed, checks run, commit SHA, limitations, and next recommendation.
- Keep docs current when priorities change.
- Continue implementing GitHub issues in small audited steps.

## Known Blockers

- Bitunix account activity access has returned `OPEN_API_KEY_NO_AUTHORITY` in prior diagnostics.
- Deposits, withdrawals, transfers, bonuses, rebates, and adjustments are not yet authoritative.
- Starting balance cannot be externally verified until account-flow records are trusted.

## Next Planned Issue

Run live `borun` and `botrun` validation with Bruce's configured local environment.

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
- Startup diagnostics.
- First-run setup helper pending Issue #20 completion.

## Current Technical Debt

- Installation and first-run setup are still manual until Issue #20 is validated.
- Withdrawals remain unavailable in Telegram reports.
- Tax/account activity import remains diagnostic.
