# BruceOS Backlog

This file captures future ideas so they are not lost. Items move into `ROADMAP.md` only when they become active priorities.

## High Priority

- Live Bitunix validation with Bruce's credentialed environment.
- Resolve Bitunix Spot Tax/account activity authorization.
- Validate deposits, withdrawals, transfers, fees, rewards, bonuses, rebates, and adjustments against Bitunix mobile activity.
- Promote proven account activity categories into the authoritative ledger.
- Anchor starting balance once account-flow records are trusted.
- Add one-command local test runner.
- Add CI workflow for offline tests.
- Improve startup diagnostics for missing `.env`, missing `.venv`, missing dependencies, and missing Telegram settings.
- Improve installation and first-run setup.
- Keep `PROJECT_STATE.md`, `ROADMAP.md`, and `DECISION_LOG.md` current after each issue.

## Medium Priority

- Automatic Telegram report scheduling.
- Telegram report preview command that does not send.
- Telegram error handling and retry behavior.
- Coinbase integration.
- Robinhood integration.
- Email reports.
- Discord reporting.
- More durable audit views for raw Tax/account activity records.
- Better account-balance reconciliation once withdrawals and deposits are trusted.
- One-command database inspection/report export.
- Export selected reports to CSV.
- Formalize test fixtures for Bitunix API response shapes.
- Document common operating commands for Windows and Linux separately.

## Low Priority

- Web dashboard, deferred until accounting is trusted.
- Multi-exchange abstraction.
- Google Sheets export.
- Rich Telegram commands and menus.
- Daily/weekly/monthly report variants.
- Historical charting.
- Alerting for unusual losses or missing data.
- Packaging or service installation.
- Full scheduler/service manager.
- Larger framework or plugin architecture.

## Discovered Ideas And Notes

- Keep trade fills diagnostic unless a future issue proves they add authoritative settlement value.
- Keep Tax/account activity diagnostic until live evidence proves category coverage and signs.
- Prefer unavailable over false zero for withdrawals.
- Any future interface should consume accounting output rather than duplicate formulas.
- Future AI agents should update this backlog when new ideas appear.
