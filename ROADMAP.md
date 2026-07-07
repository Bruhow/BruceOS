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

History Positions remain the authoritative trading source. Trade fills remain diagnostic only. Tax/account activity records are stored and inspected as a possible richer account-flow source, but they are not authoritative yet. The endpoint map is documented in `BITUNIX_ACCOUNTING_MODEL.md`.

## Active Issue
Issue #14: add a durable accounting and sync test suite.

Scope:
- Add offline tests for History Positions pagination behavior.
- Add offline tests for settled-position ledger duplicate protection.
- Add offline tests for ledger math and balance movement totals.
- Add offline tests for Central-time report periods.
- Do not work on Tax endpoint access, scheduling, or dashboards in this issue.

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
- GitHub Issue #11 created for Spot Tax authority diagnostics.
- Safe Spot/Tax authority diagnostics added for Issue #11.
- One-shot Telegram partner-settlement report for Issue #12.
- Simplified Telegram P&L report format for Issue #13.
- Offline accounting-core tests for Issue #14.

## Next Three Priorities
1. Run live `borun` validation with real Bitunix credentials and known mobile-app account activity records.
2. Decide whether Tax/account activity records should be promoted for deposits, withdrawals, transfers, account adjustments, bonuses, or rebates.
3. Add a one-command local test runner or CI workflow for the checked-in offline test suite.

## Deferred Items
- Scheduled Telegram reporting.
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
- Do any private or undocumented Bitunix account-flow endpoints exist beyond the official Futures docs, Spot Tax docs, and GitHub demo repo?

## Known Bugs / Technical Debt
- Live Bitunix validation still depends on Bruce's credentialed environment.
- Deposits, withdrawals, transfers, adjustments, bonuses, and rebates are not yet part of the authoritative ledger.
- The accounting engine is ledger-derived and cannot produce externally verified starting balances until account-flow records are promoted.
- Tests are checked in, but there is not yet a one-command test runner or CI workflow.
- History Positions are authoritative for realized trading activity only until a richer ledger source is proven.
