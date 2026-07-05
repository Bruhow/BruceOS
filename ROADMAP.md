# BruceOS Roadmap

## Vision
BruceOS is Bruce's personal automation platform for durable, auditable agents. The Bitunix agent is the first accounting-grade workflow: it should preserve raw exchange data, build a complete ledger, and produce trustworthy reports before any alerts or Telegram delivery are added.

## Current Architecture
```text
Bitunix API
  -> Importer
  -> SQLite
  -> Ledger
  -> Accounting Engine
  -> Reporting
```

History Positions are the authoritative trading source for now. Trade fills remain diagnostic only because they are not sufficient for settled daily accounting. The Tax endpoint is stored and inspected as a candidate richer ledger source, but it is not promoted until live output proves it covers Bruce's needs.

## Completed Milestones
- BruceOS repository foundation and shell commands.
- Bitunix account check and recent trade diagnostics.
- SQLite storage for recent trade fills.
- Shared core logging and time utilities.
- America/Chicago daily summary boundaries.
- Settled History Positions import into `ledger_transactions`.
- Reconciliation diagnostics for included ledger rows and excluded fills.
- Stable ledger IDs and corrected P&L, fee, and funding derivation.
- Diagnostic Bitunix Tax endpoint probing and raw Tax record audit storage.
- Paginated and incremental History Positions synchronization.
- Accounting reports for Today, Yesterday, Last 7 Days, Last 30 Days, Month-to-Date, Year-to-Date, and Lifetime.

## Active Sprint
- Validate the accounting engine against live Bitunix History Positions.
- Run `BITUNIX_REPORT_DATE=YYYY-MM-DD borun` for known trading days and compare output against manual account records.
- Decide whether the Bitunix Tax endpoint should become the authoritative ledger source for deposits, withdrawals, transfers, and account adjustments.

## Future Milestones
- Promote a richer account-flow source when proven reliable.
- Add durable tests around importer pagination, duplicate protection, and reporting math.
- Add backfill controls for specific date ranges.
- Add structured report output for downstream consumers.
- Build Telegram reporting only after the backend ledger is trusted.

## Long-term Goals
- Maintain an indefinitely scalable personal trading ledger.
- Support additional exchanges and wallets behind the same ledger/accounting model.
- Automate daily, weekly, monthly, and tax-period reporting.
- Keep raw source records auditable so every reported number can be traced back to exchange data.
- Grow BruceOS into a modular personal operations platform without sacrificing simplicity.
