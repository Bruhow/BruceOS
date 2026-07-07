# Account History Diagnostic Implementation Spec

Snapshot date: 2026-07-07

## Purpose

This document defines the next BruceOS implementation target: a read-only account history diagnostic command.

The goal is to learn which documented account-history sources can explain deposits, withdrawals, internal movements, fees, tax labels, bonuses, rebates, and adjustments. This work must remain diagnostic until the data is proven and tested.

## Source order

Use these sources in order:

1. Bitunix OpenAPI documentation root.
2. Bitunix Spot documentation.
3. Bitunix Spot User account-history documentation.
4. Bitunix Tax Filing documentation.
5. BitunixOfficial open-api Demo folder, especially Demo/Python.

The OpenAPI root establishes the overall docs structure. The Spot docs identify the account-history sources. The Tax Filing docs identify the tax-export source. The official Python demo should be checked before changing any signing or body-serialization behavior.

## Implementation target

Add one standalone diagnostic command for read-only account-history checks.

Suggested command name:

`bohistory`

Suggested script location:

`agents/bitunix/account_history_diagnostics.py`

## Required behavior

The diagnostic command should:

- load existing Bitunix configuration;
- use existing signed request helpers if they match the official Python demo;
- use a bounded recent reporting window;
- check the documented read-only Spot account-history sources;
- check the tax-export source;
- log response status, response code, response message, record counts, response data keys, returned field names, and simple type/status counts;
- treat empty responses as useful evidence;
- treat permission failures as useful evidence;
- avoid printing secrets;
- avoid raw record dumps by default;
- avoid changing authoritative ledger behavior.

## Accounting policy

This issue must not change:

- History Positions as the authoritative realized trading source;
- realized PnL math;
- fee math;
- funding math;
- accounting report totals;
- Telegram report totals;
- ledger authority.

The output is evidence only. Any promotion of account-history records into accounting must be a later issue with tests.

## Evidence needed from first live run

After implementation, Bruce should run the command locally and paste the sanitized output. The output should answer:

- which read-only source is accessible;
- which source returns inbound movement records;
- which source returns outbound movement records;
- which source returns internal movement records;
- which source returns fee fields;
- which source returns broader tax/export labels;
- whether any source is blocked by API authority.

## Completion requirements

The implementation completion comment should include:

- files added;
- files updated;
- sources reviewed;
- command name;
- checks run;
- limitations;
- confirmation that no accounting behavior changed;
- recommended next issue.
