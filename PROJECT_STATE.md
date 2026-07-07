# BruceOS Project State

Snapshot date: 2026-07-07

## Current Milestone

Read-only account history diagnostics.

## Current Issue

GitHub Issue #24: Add read-only account history diagnostics.

## Latest Production Commit

`fdaa957` - Add account history diagnostic source guidance.

## Waiting On Bruce

- Add Telegram setup when ready.
- Run the next diagnostic command locally after it is implemented.
- Provide observed Bitunix mobile account activity for a known America/Chicago day if future account-flow validation requires comparison.

## Waiting On Codex

- Finish Issue #24 validation, commit, GitHub issue comment, and push.
- Use the OpenAPI root, Spot docs, Tax Filing docs, and official Python demo before changing request signing.
- Keep docs current when priorities change.
- Continue implementing GitHub issues in small audited steps.

## Known Blockers

- Bitunix Tax Filing currently returns `OPEN_API_KEY_NO_AUTHORITY` in live diagnostics.
- Historical account-flow records are not yet promoted into the authoritative ledger.
- Starting balance cannot be externally verified until account-flow records are trusted.

## Next Planned Issue

After Issue #24, use the diagnostic results to decide whether account-flow records can remain diagnostic, need additional mapping, or can be promoted in a separate tested issue.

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
- First-run setup helper.
- Bitunix Futures field map.
- Account-history diagnostic source guidance.
- Read-only `bohistory` account-history diagnostic command.

## Current Technical Debt

- Telegram credentials are not yet configured in Bruce's local environment.
- Withdrawals remain unavailable in Telegram reports.
- Tax/account activity import remains diagnostic and blocked by API authority.
- `bohistory` live output has not yet been reviewed against Bitunix mobile account activity.
