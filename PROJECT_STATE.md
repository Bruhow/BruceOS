# BruceOS Project State

Snapshot date: 2026-07-07

## Current Milestone

Basic CI for offline tests.

## Current Issue

GitHub Issue #18: Add basic CI for offline tests.

## Latest Production Commit

`2b42e48` - Use python3 for offline test command.

## Waiting On Bruce

- Run live `borun` with credentialed Bitunix environment.
- Run `botrun` with Telegram credentials when ready.
- Provide observed Bitunix mobile account activity for a known America/Chicago day to validate deposits, withdrawals, and transfers.
- Decide when Tax/account activity evidence is strong enough to promote into the authoritative ledger.

## Waiting On Codex

- Finish Issue #18 and comment with files changed, checks run, commit SHA, limitations, and next recommendation.
- Keep docs current when priorities change.
- Continue implementing GitHub issues in small audited steps.

## Known Blockers

- Bitunix Tax/account activity access has returned `OPEN_API_KEY_NO_AUTHORITY` in prior diagnostics.
- Deposits, withdrawals, transfers, bonuses, rebates, and adjustments are not yet authoritative.
- Starting balance cannot be externally verified until account-flow records are trusted.
- Runtime environment setup is still manual.

## Next Planned Issue

Improve startup diagnostics for missing `.env`, missing `.venv`, missing dependencies, and missing Telegram settings.

## Current Production Capabilities

- Bitunix futures account check.
- Recent trade-fill diagnostic storage.
- Paginated incremental History Positions import.
- SQLite ledger for settled P&L, fees, and funding.
- Accounting reports for standard periods.
- One-shot Telegram P&L report.
- Offline accounting and Telegram formatting tests.
- One-command offline test runner.
- Basic GitHub Actions CI workflow for offline tests pending Issue #18 completion.

## Current Technical Debt

- Runtime environment setup is still manual.
- Startup diagnostics are still minimal.
- Withdrawals remain unavailable in Telegram reports.
- Tax/account activity import remains diagnostic.
