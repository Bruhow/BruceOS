# BruceOS

BruceOS is a personal automation platform created by Bruce Howard.

Mission:
- Run autonomous AI agents 24/7.
- Automate personal and business workflows.
- Host crypto research and trading tools.
- Integrate with Google, Outlook, Telegram, and other services.
- Provide a secure, modular platform for future automation.

Status:
Foundation complete.

Last verified: ChatGPT GitHub integration is operational.

## Running BruceOS

Load the shell commands:

```bash
source ~/BruceOS/scripts/commands.sh
```

Update BruceOS:

```bash
bos
```

Run the Bitunix agent:

```bash
borun
```

Run read-only Bitunix account history diagnostics:

```bash
bohistory
```

Probe multiple Central days without changing code:

```bash
BITUNIX_ACCOUNT_HISTORY_LOOKBACK_DAYS=7 bohistory
BITUNIX_ACCOUNT_HISTORY_START_DATE=2026-07-01 BITUNIX_ACCOUNT_HISTORY_END_DATE=2026-07-08 bohistory
```

Print diagnostic normalized category counts without dumping raw records:

```bash
BITUNIX_ACCOUNT_HISTORY_NORMALIZED_COUNTS=1 bohistory
```

`bohistory` stores normalized diagnostic account-history records in `runtime/data/bitunix.db` in a table separate from `ledger_transactions`. This storage is evidence only and does not change reports.

Summarize stored normalized account-history diagnostics without printing raw evidence:

```bash
bohistoryreport
BITUNIX_ACCOUNT_HISTORY_REPORT_LIMIT=25 bohistoryreport
```

Send the concise Telegram P&L report once:

```bash
botrun
```

Run offline tests:

```bash
botest
```

The Bitunix agent stores trade history in `runtime/data/bitunix.db`. The `bohistory` command probes documented read-only Spot account-history and Tax Filing sources for evidence only; it does not change accounting totals or submit account actions.

## Telegram P&L Report

Add these values to `agents/bitunix/.env` or the shell environment:

```bash
TELEGRAM_BOT_TOKEN=your_bot_token
TELEGRAM_CHAT_ID=your_chat_id
```

The one-shot `botrun` command sends Today, Yesterday, 7 Days, and 30 Days P&L numbers. Withdrawals are shown as unavailable until Bitunix account activity access is resolved.

## Project Knowledge

Start here when resuming BruceOS development:

- `PROJECT_STATE.md`
- `PROJECT_BIBLE.md`
- `ROADMAP.md`
- `DECISION_LOG.md`
- `BACKLOG.md`
- `AI_HANDOFF.md`

## Tests

Run all checked-in offline tests from the repository root:

```bash
python3 scripts/run_tests.py
```

After loading the shell command shortcuts, the same runner is available as:

```bash
botest
```

For troubleshooting, the current offline tests can still be run directly:

```bash
python3 agents/bitunix/test_accounting_core.py
python3 agents/bitunix/test_telegram_report.py
python3 agents/bitunix/test_account_history_diagnostics.py
```

GitHub Actions also runs the offline test suite on pushes to `main` and pull requests targeting `main`.
