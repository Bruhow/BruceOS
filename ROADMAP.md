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

History Positions remain the authoritative trading source. Trade fills remain diagnostic only. Futures account and WebSocket balance fields are live state only. Tax/account activity records are diagnostic only and are not authoritative. The endpoint map is documented in `BITUNIX_ACCOUNTING_MODEL.md`; the Futures field map is documented in `BITUNIX_FUTURES_FIELD_MAP.md`. The active work adds a read-only summary command for stored normalized account-history diagnostics while keeping them separate from `ledger_transactions`.

## Active Issue

Issue #27: add diagnostic storage report command.

Scope:

- Report total stored normalized records.
- Report counts by source, category, and asset.
- Report earliest and latest stored timestamps.
- Show recent non-unknown records without raw evidence.
- Do not log secrets.
- Do not perform account actions or place orders.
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
- One-command offline test runner for Issue #17.
- Basic GitHub Actions CI workflow for Issue #18.
- Startup diagnostics for Issue #19.
- First-run setup helper for Issue #20.
- Live Bitunix validation for Issue #21.
- Bitunix Futures field map for Issue #22.
- Account-history diagnostic source guidance.
- Account-history diagnostic implementation spec.
- Read-only `bohistory` account-history diagnostics for Spot account balance, Spot user info, Spot withdrawal/internal-transfer history, Spot deposit/internal-transfer history, and Spot Tax Filing export.
- Multi-day `bohistory` lookback and explicit Central date range diagnostics.
- Diagnostic account-history normalization and optional normalized count output.
- Diagnostic-only normalized account-history storage separate from `ledger_transactions`.

## Next Three Priorities

1. Run `bohistory` and `bohistoryreport` live, then compare sanitized output against Bitunix mobile account activity for a known Central day.
2. Decide from stored diagnostic output whether account-flow records need more mapping or can be promoted in a separate tested issue.
3. Add Telegram credential setup and one-shot send validation.

## Deferred Items

- Scheduled Telegram reporting.
- Web dashboard.
- Multi-exchange support.
- Large framework or service architecture.
- Automatic tax/export production reporting.
- Coinbase and Robinhood integrations.
- Email and Discord reporting.

## Open Questions

- Which documented read-only account-history source best covers deposits, withdrawals, transfers, bonuses, rebates, and adjustments after the first `bohistory` live run?
- Which source should become authoritative for account-flow records after diagnostics are validated?
- How should starting balance be externally anchored once a complete account-flow source is proven?
- Should BruceOS store live account snapshots for operational visibility while keeping them out of historical ledger math?

## Known Bugs / Technical Debt

- Telegram credentials are not yet configured in Bruce's local environment.
- Deposits, withdrawals, transfers, adjustments, bonuses, and rebates are not yet part of the authoritative ledger.
- The accounting engine is ledger-derived and cannot produce externally verified starting balances until account-flow records are promoted.
- Tax/account activity import remains diagnostic and blocked by API authority.
- `bohistory` live output has not yet been reviewed against Bitunix mobile account activity.
- Stored normalized account-history diagnostics need live review before any promotion path is considered.
