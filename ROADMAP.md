# BruceOS Roadmap

Simple rule: update this file when priorities change.

For durable context, read:

1. `PROJECT_STATE.md`
2. `PROJECT_BIBLE.md`
3. `DECISION_LOG.md`
4. `BACKLOG.md`
5. `AI_HANDOFF.md`

## Current Status

BruceOS is focused on making the Bitunix accounting backend reliable before expanding automation. The current flow is:

```text
Bitunix API
  -> Importer
  -> SQLite
  -> Ledger
  -> Accounting Engine
  -> Reporting Interfaces
```

History Positions remain the authoritative trading source. Trade fills remain diagnostic only. Tax/account activity records are stored and inspected as a possible richer account-flow source, but they are not authoritative yet. The endpoint map is documented in `BITUNIX_ACCOUNTING_MODEL.md`.

## Active Issue

Issue #17: add a one-command offline test runner.

Scope:

- Add a small standard-library test runner for checked-in offline tests.
- Add a shell shortcut if appropriate.
- Keep offline tests independent of live Bitunix credentials, Telegram credentials, `.env`, and runtime databases.
- Resolve the fresh-environment `requests` dependency problem in the test layer.
- Update `README.md` and Project Brain docs where useful.
- Do not change product accounting behavior.

## Completed Milestones

- BruceOS repository foundation and shell commands.
- Bitunix account check and recent trade diagnostics.
- SQLite storage for recent trade fills.
- Shared core logging, formatting, and time utilities.
- America/Chicago reporting day boundaries.
- Daily summary using Central time.
- Settled History Positions import into `ledger_transactions`.
- Reconciliation diagnostics for included ledger rows and excluded fills.
- Stable ledger IDs and corrected P&L, fee, and funding derivation.
- Diagnostic Bitunix Tax endpoint probing and raw Tax record audit storage.
- Paginated and incremental History Positions synchronization.
- Accounting reports for Today, Yesterday, Last 7 Days, Last 30 Days, Month-to-Date, Year-to-Date, and Lifetime.
- Lightweight roadmap and decision log.
- Diagnostic account activity import table derived from Tax Filing records.
- Tax endpoint POST signing aligned so the signed compact JSON body is the exact body sent.
- Official Bitunix accounting endpoint map documented in `BITUNIX_ACCOUNTING_MODEL.md`.
- Safe Spot/Tax authority diagnostics added for Issue #11.
- One-shot Telegram partner-settlement report for Issue #12.
- Simplified Telegram P&L report format for Issue #13.
- Offline accounting-core tests for Issue #14.
- Project brain documentation for Issue #16.

## Next Three Priorities

1. Finish Issue #17 and audit the one-command offline test runner.
2. Add a basic GitHub Actions CI workflow for offline tests if Issue #17 does not include CI.
3. Improve startup diagnostics for missing `.env`, missing `.venv`, missing dependencies, and missing Telegram settings.

## Deferred Items

- Scheduled Telegram reporting.
- Web dashboard.
- Multi-exchange support.
- Large framework or service architecture.
- Automatic tax/export production reporting.
- Coinbase and Robinhood integrations.
- Email and Discord reporting.

## Open Questions

- Does the Bitunix Tax endpoint include every futures account-flow category Bruce needs?
- Are trading fees represented as separate Tax records, embedded `feeAmount` fields, or both?
- Which source should become authoritative for deposits, withdrawals, transfers, bonuses, rebates, and adjustments?
- How should starting balance be anchored once a complete account-flow source is proven?
- Should CI be added as part of Issue #17 or as the next small issue?
- Do any private or undocumented Bitunix account-flow endpoints exist beyond the official Futures docs, Spot Tax docs, and GitHub demo repo?

## Known Bugs / Technical Debt

- Live Bitunix validation still depends on Bruce's credentialed environment.
- Deposits, withdrawals, transfers, adjustments, bonuses, and rebates are not yet part of the authoritative ledger.
- The accounting engine is ledger-derived and cannot produce externally verified starting balances until account-flow records are promoted.
- CI is not yet wired up for offline tests.
- Runtime environment setup is still manual.
- History Positions are authoritative for realized trading activity only until a richer ledger source is proven.
