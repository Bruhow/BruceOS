# BruceOS Roadmap

Simple rule: update this file when priorities change.

## Current Status
BruceOS is focused on making the Bitunix accounting backend reliable before adding delivery channels. The current Bitunix flow is:

```text
Bitunix API
  -> Importer
  -> SQLite
  -> Ledger
  -> Accounting Engine
  -> Reporting
```

History Positions remain the authoritative trading source. Trade fills remain diagnostic only. Tax endpoint records are stored and inspected as a possible richer account-flow source, but they are not authoritative yet.

## Active Issue
Issue #7: simplify project management documentation.

Scope:
- Keep project management lightweight.
- Maintain `ROADMAP.md`.
- Add `DECISION_LOG.md`.
- Do not add new Bitunix features in this issue.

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

## Next Three Priorities
1. Run live validation of the accounting engine with real Bitunix credentials and known manual account records.
2. Decide whether Tax/account-flow records should be promoted for deposits, withdrawals, transfers, account adjustments, bonuses, or rebates.
3. Add a small durable test suite for importer pagination, duplicate protection, ledger math, and report periods.

## Deferred Items
- Telegram reporting.
- Web dashboard.
- Multi-exchange support.
- Large project-management documentation set.
- Large framework or service architecture.
- Automatic tax/export production reporting.

## Open Questions
- Does the Bitunix Tax endpoint include every futures account-flow category Bruce needs?
- Are trading fees represented as separate Tax records, embedded `feeAmount` fields, or both?
- Which source should become authoritative for deposits, withdrawals, transfers, bonuses, rebates, and adjustments?
- How should starting balance be anchored once a complete account-flow source is proven?
- What exact daily report format should Telegram send once the backend is trusted?

## Known Bugs / Technical Debt
- Live Bitunix validation still depends on Bruce's credentialed environment.
- Deposits, withdrawals, transfers, adjustments, bonuses, and rebates are not yet part of the authoritative ledger.
- The accounting engine is ledger-derived and cannot produce externally verified starting balances until account-flow records are promoted.
- Tests are currently smoke checks run manually from Codex, not a checked-in automated test suite.
- History Positions are authoritative for realized trading activity only until a richer ledger source is proven.
