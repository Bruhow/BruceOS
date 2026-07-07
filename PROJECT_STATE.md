# BruceOS Project State

Snapshot date: 2026-07-07

## Current Milestone

Project brain / durable repository knowledge base.

## Current Issue

GitHub Issue #16: Build the BruceOS Project Brain.

Note: Bruce requested Issue #14, but GitHub assigned this newly created issue as #16 because #14 already exists upstream.

## Latest Production Commit

`5cf3e5d` - Add durable accounting and sync test suite.

## Waiting On Bruce

- Run live `borun` with credentialed Bitunix environment.
- Run `botrun` with Telegram credentials when ready.
- Provide observed Bitunix mobile account activity for a known America/Chicago day to validate deposits, withdrawals, and transfers.
- Decide when Tax/account activity evidence is strong enough to promote into the authoritative ledger.

## Waiting On Codex

- Build the project knowledge base in this issue.
- Keep docs current when priorities change.
- Continue implementing GitHub issues in small audited steps.

## Known Blockers

- Bitunix Tax/account activity access has returned `OPEN_API_KEY_NO_AUTHORITY` in prior diagnostics.
- Deposits, withdrawals, transfers, bonuses, rebates, and adjustments are not yet authoritative.
- Starting balance cannot be externally verified until account-flow records are trusted.
- No one-command test runner or CI workflow yet.

## Next Planned Issue

Add a one-command local test runner or CI workflow for the checked-in offline tests.

## Current Production Capabilities

- Bitunix futures account check.
- Recent trade-fill diagnostic storage.
- Paginated incremental History Positions import.
- SQLite ledger for settled P&L, fees, and funding.
- Accounting reports for standard periods.
- One-shot Telegram P&L report.
- Offline accounting and Telegram formatting tests.

## Current Technical Debt

- Runtime environment setup is still manual.
- Tests are scripts, not wired into one command or CI.
- Withdrawals remain unavailable in Telegram reports.
- Tax/account activity import remains diagnostic.
