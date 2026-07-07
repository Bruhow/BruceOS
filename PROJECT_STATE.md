# BruceOS Project State

Snapshot date: 2026-07-07

## Current Milestone

Bitunix Futures field mapping.

## Current Issue

GitHub Issue #22: Map Bitunix Futures fields from official docs.

## Latest Production Commit

`797590e` - Improve first-run setup.

## Waiting On Bruce

- Add Telegram setup when ready.
- Provide observed Bitunix mobile account activity for a known America/Chicago day if future account-flow validation requires comparison.
- Decide whether to contact Bitunix support about Tax/account activity endpoint permissions.

## Waiting On Codex

- Finish Issue #22 and comment with files changed, sources reviewed, confirmed mapping, gaps, and next recommendation.
- Keep docs current when priorities change.
- Continue implementing GitHub issues in small audited steps.

## Known Blockers

- Bitunix account activity access has returned `OPEN_API_KEY_NO_AUTHORITY` in live diagnostics.
- Documented Futures endpoints reviewed so far do not expose historical deposits, withdrawals, transfers, rebates, bonuses, or adjustments.
- Starting balance cannot be externally verified until account-flow records are trusted.

## Next Planned Issue

Investigate Bitunix Tax/account activity permission path or add optional live account snapshot storage.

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
- Bitunix Futures field map pending Issue #22 completion.

## Current Technical Debt

- Telegram credentials are not yet configured in Bruce's local environment.
- Withdrawals remain unavailable in Telegram reports.
- Tax/account activity import remains diagnostic and blocked by API authority.
- Optional live account snapshot storage has not been added.
