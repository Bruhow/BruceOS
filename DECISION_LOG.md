# BruceOS Decision Log

This file records major project decisions and why they were made.

## America/Chicago Defines Reporting Days
Decision: BruceOS reports daily trading activity from midnight to midnight in `America/Chicago`.

Why: Bruce reviews results by local Central time, including daylight saving time. Storage can remain UTC, but report boundaries must match the way Bruce reads a trading day.

## Open Positions Are Not Counted In Realized Daily P&L
Decision: Open positions and unrealized P&L are not included in realized daily profit/loss.

Why: Realized reporting should only include settled activity. Unrealized P&L changes while positions are open and would make daily performance unstable and hard to reconcile.

## Trade Fills Are Diagnostic Only
Decision: Trade fills remain diagnostic only.

Why: Fills are useful for investigating execution details, but they are not sufficient for settled daily accounting. They can miss settlement-level context such as closed-position P&L, funding, and account movements.

## History Positions Are Authoritative For Now
Decision: Bitunix History Positions are authoritative until a better ledger is proven.

Why: History Positions currently provide the settled realized P&L, fees, and funding needed for trading accounting. A richer Tax/account-flow source may replace or supplement this later, but only after live validation.

## Telegram Is Preferred Over A Web Dashboard
Decision: Telegram is the preferred reporting interface over a web dashboard.

Why: Bruce wants lightweight daily operational reporting, not a larger UI surface. Telegram should be built only after the backend ledger is trusted.

## Keep Project Management Lightweight
Decision: Project management should stay lightweight.

Why: The project is moving quickly and does not need heavy process overhead. A small set of clear docs is easier to keep current than a large documentation system.

## Use ROADMAP.md And DECISION_LOG.md Only For Now
Decision: Use `ROADMAP.md` and `DECISION_LOG.md` as the only project-management documents for now.

Why: These two files cover priorities and major decisions without creating five separate documents to maintain.

## Document The Bitunix Accounting Model Before Promotion
Decision: Keep the Bitunix endpoint map in `BITUNIX_ACCOUNTING_MODEL.md` and require live validation before promoting Tax/account activity rows into the authoritative ledger.

Why: Official Futures docs support History Positions for settled realized P&L, fees, and funding. Official Spot Tax docs expose deposits, withdrawals, transfers, and account activity categories, but those rows still need to be reconciled against Bruce's real mobile-app account activity before they drive reporting.
