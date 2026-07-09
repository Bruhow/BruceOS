# BruceOS Project State

Snapshot date: 2026-07-08

## Current Milestone

Diagnostic account-history classification.

## Current Issue

Next issue: Add diagnostic record normalization.

## Latest Production Commit

`28ae0bd` - Add multi-day account history diagnostics.

## Waiting On Bruce

- Add Telegram setup when ready.
- Run `bohistory` with normalized counts after the diagnostic normalizer is implemented.
- Provide observed Bitunix mobile account activity for a known America/Chicago day if future account-flow validation requires comparison.

## Waiting On Codex

- Implement a diagnostic-only account-history record normalizer.
- Keep account-history diagnostics read-only and evidence-only.
- Keep docs current when priorities change.
- Continue implementing GitHub issues in small audited steps.

## Known Blockers

- Bitunix Tax Filing currently returns `OPEN_API_KEY_NO_AUTHORITY` in live diagnostics.
- Historical account-flow records are not yet promoted into the authoritative ledger.
- Starting balance cannot be externally verified until account-flow records are trusted.

## Next Planned Issue

After Issue #25, use multi-day diagnostic results to decide whether Spot account-history records need additional mapping, diagnostic storage, or a later tested promotion path.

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
