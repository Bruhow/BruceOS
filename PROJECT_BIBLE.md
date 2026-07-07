# BruceOS Project Bible

This file is the durable operating manual for BruceOS. If a future ChatGPT or Codex session has no chat history, start here.

## Vision

BruceOS is Bruce Howard's personal automation operating system. Its first production mission is trusted crypto trading accounting and concise reporting. The long-term mission is a secure, modular automation platform that can run personal and business workflows continuously.

BruceOS should make Bruce more informed with less manual work. It should not become a maze of dashboards, frameworks, or clever abstractions before the accounting foundation is trustworthy.

## Long-Term Goals

- Maintain an accurate Bitunix trading ledger.
- Reconcile realized P&L, fees, funding, deposits, withdrawals, transfers, bonuses, rebates, and adjustments.
- Send concise operational reports through Telegram.
- Add automation channels such as email or Discord only when they consume trusted accounting output.
- Add additional financial sources such as Coinbase and Robinhood after the Bitunix accounting model is stable.
- Keep a durable project memory inside the repository so development can continue across AI sessions.
- Eventually support scheduled reporting, startup diagnostics, and easier installation.

## Architecture

Current Bitunix architecture:

```text
Bitunix API
  -> Importer
  -> SQLite
  -> Ledger
  -> Accounting Engine
  -> Reporting Interfaces
```

Important source boundaries:

- Futures History Positions are the current authoritative source for settled futures trading P&L, fees, and funding.
- Trade fills are diagnostic only.
- Spot Tax/account activity records are diagnostic candidates for deposits, withdrawals, transfers, and related balance movement.
- Telegram consumes accounting output. It must not recalculate accounting independently.

## Repository Structure

- `agents/bitunix/`: Bitunix agent, API client, SQLite persistence, accounting, reports, and tests.
- `core/`: Small reusable utilities such as logging, formatting, and time conversion.
- `scripts/`: Shell wrappers such as `borun` and `botrun`.
- `runtime/data/`: Local runtime SQLite data, not committed.
- `BITUNIX_ACCOUNTING_MODEL.md`: Endpoint and accounting-source map.
- `ROADMAP.md`: Current priorities and milestones.
- `DECISION_LOG.md`: Major decisions and rationale.
- `PROJECT_STATE.md`: Short current-state snapshot.
- `BACKLOG.md`: Future ideas by priority.
- `AI_HANDOFF.md`: Required workflow for future AI agents.

## Design Philosophy

BruceOS favors simple, inspectable code. The project should move forward in small GitHub issues that leave the repo cleaner and more self-describing.

The system should be boring in the best way:

- Few moving parts.
- Explicit data flow.
- Durable local storage.
- Plain text documentation.
- Reproducible diagnostics.
- Clear logs.
- Conservative promotion from diagnostic data into authoritative accounting.

## Engineering Principles

- Accounting correctness before features.
- Interfaces consume the accounting engine.
- Never duplicate accounting logic in Telegram, dashboards, or other delivery channels.
- Keep API imports, raw/audit storage, ledger normalization, accounting, and reporting as separate responsibilities.
- Prefer deterministic IDs and duplicate protection.
- Store raw API responses when investigating uncertain sources.
- Do not print secrets.
- Do not commit `.env`, `.venv`, runtime databases, or generated local state.
- Prefer small modules over a large framework.
- Add tests when accounting, sync, or report behavior changes.
- Use America/Chicago for reporting days.
- Document unresolved divergences immediately.

## Coding Conventions

- Keep Python simple and standard-library first unless the dependency already exists or clearly pays for itself.
- Use SQLite for local durable state.
- Keep runtime files under `runtime/data/`.
- Use `Decimal` for money-like calculations.
- Preserve signs from authoritative sources unless a decision log entry says otherwise.
- Use `core.time_utils` for time boundaries and conversions.
- Use `core.formatting` for money formatting.
- Keep user-facing command wrappers in `scripts/`.
- Keep tests executable as simple Python scripts until a test runner or CI is added.

## What BruceOS Is Not

- Not a web dashboard first.
- Not a broad trading bot framework yet.
- Not a place for speculative features before accounting is trusted.
- Not a replacement for source-of-truth exchange records.
- Not a system where Telegram or another interface owns business logic.
- Not a project where chat history is the only memory.

## Simplicity Over Cleverness

Prefer the simplest implementation that can be audited. Avoid abstractions that exist only because a framework might need them later. If the same concept appears twice, consider a small helper. If a concept is still uncertain, keep it diagnostic and document the uncertainty.

## Accounting Correctness Before Features

Every reporting feature depends on the accounting model. If the accounting source is uncertain, the report must say so. Withdrawals currently display as unavailable unless BruceOS can prove them for the period.

## Interfaces Consume The Accounting Engine

Telegram, future dashboards, email reports, Discord, and any other interface must call the accounting/reporting layer. They should format and deliver results, not derive independent P&L, fees, funding, withdrawals, or balances.

## Never Duplicate Accounting Logic

If a report needs a number, that number should come from the accounting engine or a shared report builder. Duplicated formulas create silent divergence. When a new metric is needed, add it once to the accounting/reporting layer and test it.

## Conservative Engineering Approach

Promote data sources slowly:

1. Discover endpoint.
2. Confirm official docs or official examples.
3. Add diagnostic import.
4. Store raw records.
5. Compare against Bruce's observed exchange/mobile records.
6. Add tests.
7. Promote into authoritative ledger only after evidence supports it.

## How Bruce Likes To Work

- Bruce should not have to manage the roadmap manually.
- ChatGPT acts as Technical Lead: planning, architecture, QA, issue writing, and Codex review.
- Codex implements GitHub issues, runs checks, pushes commits, and comments on issues.
- Bruce runs commands, pastes outputs, and makes business decisions when needed.
- Every Codex issue should be audited.
- Scope creep should be avoided.
- Simple solutions are preferred.
- Keep forward momentum.
- Never leave unresolved divergences undocumented.
- If the system cannot prove a number, it should say unavailable rather than pretend.

## Development Rule Of Thumb

When in doubt, make BruceOS more trustworthy, more legible, or easier for the next AI to continue. If a change does none of those things, it probably should wait.
