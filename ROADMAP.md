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

History Positions remain the authoritative trading source. Trade fills remain diagnostic only. Futures account and WebSocket balance fields are live state only. Tax/account activity records are stored and inspected as a possible richer account-flow source, but they are not authoritative and the live key currently lacks authority for the Tax Filing endpoint. The endpoint map is documented in `BITUNIX_ACCOUNTING_MODEL.md`; the Futures field map is documented in `BITUNIX_FUTURES_FIELD_MAP.md`.

## Active Issue

Issue #22: map Bitunix Futures fields from official docs.

Scope:

- Document official Futures endpoint and field coverage.
- Classify fields as authoritative, diagnostic, live state, action endpoint, or unavailable.
- Confirm whether current BruceOS accounting assumptions should change.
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

## Next Three Priorities

1. Finish Issue #22 and audit the Bitunix Futures field map.
2. Investigate the Bitunix Tax/account activity permission path.
3. Add optional live account snapshot storage from the Futures Single Account endpoint.

## Deferred Items

- Scheduled Telegram reporting.
- Web dashboard.
- Multi-exchange support.
- Large framework or service architecture.
- Automatic tax/export production reporting.
- Coinbase and Robinhood integrations.
- Email and Discord reporting.

## Open Questions

- Can the Bitunix Tax Filing endpoint be enabled for Bruce's current key, a separate Spot key, or a different API permission setting?
- Which source should become authoritative for deposits, withdrawals, transfers, bonuses, rebates, and adjustments if Tax remains unavailable?
- How should starting balance be externally anchored once a complete account-flow source is proven?
- Should BruceOS store live account snapshots for operational visibility while keeping them out of historical ledger math?

## Known Bugs / Technical Debt

- Telegram credentials are not yet configured in Bruce's local environment.
- Deposits, withdrawals, transfers, adjustments, bonuses, and rebates are not yet part of the authoritative ledger.
- The accounting engine is ledger-derived and cannot produce externally verified starting balances until account-flow records are promoted.
- Tax/account activity import remains diagnostic and blocked by API authority.
- Optional live account snapshot storage has not been added.
