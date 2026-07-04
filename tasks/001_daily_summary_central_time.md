# Task 001: Bitunix daily summary using Central time

## Goal
Add a daily Bitunix summary report based on the SQLite trade database.

## BruceOS time rule
For reporting, a "day" means midnight to midnight in `America/Chicago`, including daylight saving time.

Storage should remain UTC where possible. Reporting should use Central time.

## Requirements
1. Add a daily summary from the SQLite database after trade import runs.
2. The summary should use `America/Chicago` day boundaries: 00:00:00 through 23:59:59 local time.
3. It should summarize today's trades by default.
4. Print:
   - report date in Central time
   - trade count
   - realized P&L total
   - fees total
   - net after fees
5. Keep existing Bitunix account check working.
6. Keep existing recent trade display working.
7. Keep existing SQLite duplicate detection working.
8. Keep `borun` working.
9. Do not print API secrets.
10. Do not commit `.env`, `.venv`, or the SQLite database file.
11. Keep implementation simple. Do not introduce a large framework.
12. Run syntax checks.
13. Commit with message: `Add Bitunix Central time daily summary`
14. Push to `origin main`.

## Notes
Current relevant files:
- `agents/bitunix/main.py`
- `agents/bitunix/database.py`
- `core/time_utils.py`
- `core/logging.py`
