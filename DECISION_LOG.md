# BruceOS Decision Log

This file records major project decisions and why they were made. Future agents should update it whenever an architectural or business-rule decision changes.

## America/Chicago Defines Reporting Days

Decision: BruceOS reports daily activity from midnight to midnight in `America/Chicago`.

Rationale: Bruce reviews trading results by his local Central time, including daylight saving time. Exchange timestamps can remain UTC internally, but report boundaries must match the way Bruce evaluates a trading day. This prevents confusing day splits in Telegram reports and daily reconciliation.

## Open Positions Are Not Counted In Realized Daily P&L

Decision: Open positions and unrealized P&L are excluded from realized daily P&L.

Rationale: Unrealized P&L changes while positions remain open and cannot be treated as settled performance. BruceOS is currently focused on realized reporting. Including open-position movement would make daily numbers unstable and harder to reconcile against Bitunix history.

## Trade Fills Are Diagnostic Only

Decision: Bitunix trade fills are stored and displayed only as diagnostics.

Rationale: Fills help investigate execution, but they are not sufficient for settled accounting. They do not provide the full settlement context that BruceOS needs for closed-position realized P&L, aggregate fees, funding, and account movements. If fills later become useful for an audit view, they can remain diagnostic without driving the ledger.

## History Positions Are Authoritative For Now

Decision: Bitunix Futures History Positions are the current authoritative source for settled futures trading P&L, fees, and funding.

Rationale: History Positions are currently the most trusted verified source for realized futures P&L because they reconcile with observed Bitunix position history and expose the fields BruceOS needs: `realizedPNL`, `fee`, `funding`, `positionId`, `ctime`, and `mtime`. This may change if better evidence is found, especially if a richer account-flow ledger endpoint is proven.

## Tax/Account Activity Is Diagnostic Until Proven

Decision: Bitunix Spot Tax Filing and Spot account activity records remain diagnostic until validated against Bruce's real account activity.

Rationale: Official Spot Tax docs expose promising fields for deposits, withdrawals, transfers, fees, rewards, and account categories. However, prior live diagnostics returned `OPEN_API_KEY_NO_AUTHORITY`, and the exact account/key authority model is not fully proven. BruceOS must not promote those records into authoritative ledger entries until live evidence confirms coverage, signs, and category meaning.

## Fees Reduce Account Movement

Decision: Trading fees reduce net account movement.

Rationale: Bitunix History Positions expose `fee` as deducted transaction fees during the position. BruceOS stores this as a cost, independent of realized P&L. Reports calculate net trading result as realized P&L plus funding minus fees.

## Funding Preserves The Bitunix Sign

Decision: Funding uses the sign Bitunix provides.

Rationale: Funding can be either paid or received. Reversing or normalizing the sign would hide the exchange's settlement meaning. BruceOS preserves Bitunix's funding sign and includes it in net P&L calculations.

## Withdrawals Show Unavailable Until Proven

Decision: Telegram P&L reports show `Withdrawn: unavailable` unless BruceOS can prove withdrawals for the period.

Rationale: A false `$0.00` withdrawal is worse than an unavailable value. Until account activity access is resolved and withdrawals are authoritative, reports should be honest about the missing source.

## Telegram Is Preferred Over A Web Dashboard

Decision: Telegram is the preferred reporting interface for now.

Rationale: Bruce wants lightweight operational reporting on his phone, not a larger UI surface. Telegram should consume the accounting engine and stay concise. A dashboard remains deferred until the backend ledger is trusted.

## Interfaces Must Consume The Accounting Engine

Decision: Telegram, future dashboards, email reports, and other interfaces must consume accounting/reporting output instead of recalculating business logic.

Rationale: Duplicating accounting formulas in interfaces creates silent divergence. The accounting engine is the single place for P&L, fees, funding, withdrawals, and balance movement logic. Interfaces format and deliver results only.

## SQLite Is The Local Persistence Layer

Decision: BruceOS uses SQLite under `runtime/data/` for local persistence.

Rationale: SQLite is simple, durable, inspectable, and enough for the current scale. It avoids premature service architecture while still supporting duplicate protection, raw audit storage, ledger tables, and offline tests.

## Keep The Architecture Small

Decision: BruceOS should not introduce a large framework yet.

Rationale: The project is still proving data sources and accounting behavior. A larger framework would slow iteration and make bugs harder to audit. Small modules and clear files are preferred.

## Documentation Lives In The Repository

Decision: The repository, not chat history, must become the authoritative project memory.

Rationale: BruceOS is developed across ChatGPT, Codex, GitHub issues, local runs, and live exchange outputs. Future AI agents need enough context to continue safely without relying on hidden chat history. `PROJECT_BIBLE.md`, `PROJECT_STATE.md`, `ROADMAP.md`, `BACKLOG.md`, `DECISION_LOG.md`, and `AI_HANDOFF.md` are the durable knowledge base.

## ChatGPT And Codex Have Separate Roles

Decision: ChatGPT acts as Technical Lead, and Codex implements scoped GitHub issues.

Rationale: Bruce should not have to manually manage the roadmap or project memory. ChatGPT should shape priorities, architecture, QA, and issue definitions. Codex should implement issues, run checks, commit, push, and comment with completion notes. Bruce makes business decisions and runs local commands when credentials or local state are required.

## Scope Creep Must Be Resisted

Decision: Each issue should stay narrow and avoid unrelated feature work.

Rationale: BruceOS is moving quickly through accounting-sensitive work. Mixing Tax endpoint work, Telegram formatting, scheduling, dashboard ideas, and accounting rule changes in the same issue would make review and audit harder. Unrelated ideas go to `BACKLOG.md`.
