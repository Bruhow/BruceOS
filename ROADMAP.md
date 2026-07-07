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

Issue #16: build the BruceOS project knowledge base.

Note: Bruce requested Issue #14 for this work, but GitHub assigned the newly created issue as #16 because #14 already exists.

Scope:

- Add `PROJECT_BIBLE.md`, `PROJECT_STATE.md`, `BACKLOG.md`, and `AI_HANDOFF.md`.
- Expand `DECISION_LOG.md` with rationale.
- Bring `ROADMAP.md` up to date.
- Update `README.md` only where useful.
- Do not add product features in this issue.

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

1. Add a one-command local test runner or CI workflow for the checked-in offline tests.
2. Run live `borun` and `botrun` validation with Bruce's credentialed environment.
3. Resolve and validate Bitunix account activity access for withdrawals, deposits, transfers, bonuses, rebates, and adjustments.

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
- Should the next testing milestone be a local runner, CI, or both?
- Do any private or undocumented Bitunix account-flow endpoints exist beyond the official Futures docs, Spot Tax docs, and GitHub demo repo?

## Known Bugs / Technical Debt

- Live Bitunix validation still depends on Bruce's credentialed environment.
- Deposits, withdrawals, transfers, adjustments, bonuses, and rebates are not yet part of the authoritative ledger.
- The accounting engine is ledger-derived and cannot produce externally verified starting balances until account-flow records are promoted.
- Tests are checked in, but there is not yet a one-command test runner or CI workflow.
- Runtime environment setup is still manual.
- History Positions are authoritative for realized trading activity only until a richer ledger source is proven.
