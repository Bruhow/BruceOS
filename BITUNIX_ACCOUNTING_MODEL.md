# Bitunix Accounting Model

Research sprint: GitHub Issue #10.

This document maps the Bitunix data sources BruceOS should use for accounting. It is based on official Bitunix Futures docs, official Bitunix Spot Tax docs, and the official `BitunixOfficial/open-api` GitHub demo repository.

## Current Recommendation

Use two separate source classes until live validation proves a richer ledger:

1. Futures History Positions for settled trading results.
2. Spot Tax Filing records for deposits, withdrawals, transfers, and other account activity diagnostics.

Do not promote Tax Filing records into the authoritative ledger until they are validated against Bruce's Bitunix mobile account activity screen for known days.

## Accounting Architecture

```text
Bitunix official APIs
  -> Importer
  -> SQLite raw/audit tables
  -> Ledger normalization
  -> Accounting engine
  -> Reports
```

Current production accounting should remain:

```text
Futures History Positions
  -> ledger_transactions
  -> accounting reports
```

Current diagnostic account-flow research should remain:

```text
Spot Tax Filing
  -> tax_records
  -> account_activity_records
  -> manual comparison against mobile/account activity
```

## Endpoint Map

| Accounting need | Best endpoint found | Status | Notes |
| --- | --- | --- | --- |
| Current futures balance snapshot | `GET https://fapi.bitunix.com/api/v1/futures/account` | Useful snapshot, not ledger | Provides balance-style account fields but not historical balance movements. |
| Realized closed-position P&L | `GET https://fapi.bitunix.com/api/v1/futures/position/get_history_positions` | Authoritative for now | Official response includes `realizedPNL`, `fee`, `funding`, `ctime`, `mtime`, and `positionId`. |
| Trading fees tied to settled futures positions | `GET https://fapi.bitunix.com/api/v1/futures/position/get_history_positions` | Authoritative for now | Official docs describe `fee` as deducted transaction fees during the position. BruceOS stores fees as negative ledger movement. |
| Funding tied to settled futures positions | `GET https://fapi.bitunix.com/api/v1/futures/position/get_history_positions` | Authoritative for now | Official docs describe `funding` as total funding fee during the position. Preserve Bitunix's sign. |
| Trade fills / execution diagnostics | `GET https://fapi.bitunix.com/api/v1/futures/trade/get_history_trades` | Diagnostic only | Useful for investigating fills, but not enough for settled accounting. |
| Spot API authority check | `GET https://openapi.bitunix.com/api/spot/v1/user/account` | Diagnostic auth probe | Official Spot User docs call this "Checking account balance". BruceOS uses it to test whether the selected key can call a simple private Spot endpoint. |
| Deposits | `POST https://openapi.bitunix.com/api/spot/v1/tax/filing/page` | Candidate diagnostic source | Spot Tax type codes include `DEPOSIT`, `FIAT_DEPOSIT`, and `CARD_DEPOSIT`. Needs live comparison. |
| Withdrawals | `POST https://openapi.bitunix.com/api/spot/v1/tax/filing/page` | Candidate diagnostic source | Spot Tax type codes include `WITHDRAWAL`, `FIAT_WITHDRAWAL`, `FORTUNE_BONUS_WITHDRAWAL`, `FORTUNE_FUND_WITHDRAWAL`, and `GIFT_FUND_WITHDRAWAL`. Needs live comparison. |
| Transfers | `POST https://openapi.bitunix.com/api/spot/v1/tax/filing/page` | Candidate diagnostic source | Spot Tax type codes include `TRANSFER`, `INTERNAL_TRANSFER`, `MAIN_SUB_ACCOUNT_TRANSFER`, `TRANSFER_COPY_TRADING`, `TRANSFER_BOT`, `CARD_TRANSFER_IN`, `CARD_TRANSFER_OUT`, `CFD_TRANSFER`, and `COUPON_MARGIN_TRANSFER`. Needs live comparison. |
| Bonuses, rebates, commissions, rewards | `POST https://openapi.bitunix.com/api/spot/v1/tax/filing/page` | Candidate diagnostic source | Spot Tax type codes include referral, cashback, reward, and bonus categories. Decide later whether they are income, adjustment, or excluded operational metadata. |
| General settled account ledger / account flow | No futures REST endpoint found in official docs or GitHub demo repo | Gap | The official Futures docs list account snapshot, history positions, history trades, and copy-trading transfers, but not a general futures account-flow ledger endpoint. |

## Official Source Notes

### Futures Docs

The official Futures docs expose these relevant private REST surfaces:

- Account: `GET /api/v1/futures/account`
- Position history: `GET /api/v1/futures/position/get_history_positions`
- Trade history: `GET /api/v1/futures/trade/get_history_trades`
- Copy-trading asset transfers under the copy-trading section

The History Positions response is the strongest settled trading source because it includes:

- `positionId`
- `symbol`
- `side`
- `maxQty`
- `entryPrice`
- `closePrice`
- `fee`
- `funding`
- `realizedPNL`
- `ctime`
- `mtime`
- `total`

Important interpretation:

- `realizedPNL` excludes funding and transaction fees.
- `fee` is deducted transaction fees during the position.
- `funding` is total funding fee during the position.
- `mtime` is the best available settlement-like timestamp for closed positions.

### Spot Tax Docs

The official Spot Tax Filing docs expose:

- `POST /api/spot/v1/tax/filing/page`
- Signature authentication
- Data for the main account and subaccounts associated with the API key
- A response matching the platform tax export
- Required `dataTypeCodes`

The response fields relevant to accounting are:

- `date`
- `labelEn`
- `account`
- `outgoingAsset`
- `outgoingAmount`
- `incomingAsset`
- `incomingAmount`
- `feeAsset`
- `feeAmount`
- `typeId`

This endpoint is the best discovered candidate for the mobile-app account activity Bruce is looking for, including deposits, withdrawals, transfers, conversions, card movements, rewards, and fee-like movement categories.

The official Spot User docs also expose private signed account/activity endpoints useful for authority diagnostics:

- `GET /api/spot/v1/user/account`
- `GET /api/spot/v1/user/info`
- `POST /api/spot/v1/withdraw_transfer/page`
- `POST /api/spot/v1/deposit/page`
- `POST /api/spot/v1/funds_transfer`

BruceOS currently uses only `GET /api/spot/v1/user/account` as a safe read-only probe to determine whether the selected API key has Spot/private account authority.

### Official GitHub Demo Repo

Repository: `https://github.com/BitunixOfficial/open-api`

Useful evidence from the repo:

- Python, Java, Go, Node, and PHP futures private/public demo clients are present.
- Shared signing helpers are present.
- Futures path constants include account, history positions, and history trades.
- The Python signing helper generates `SHA256(SHA256(nonce + timestamp + api_key + query_params + body) + secret_key)`.
- The Python futures private demo signs POST requests from a JSON body string.

Limitations from the repo:

- The repo is focused on Futures demo clients.
- No separate Spot Tax Filing demo client was found in the repo tree during this sprint.
- Therefore, Tax Filing is docs-backed by official Spot docs, while signing behavior is supported by the shared official signing helpers.

## Signing Model

Bitunix private REST requests use these headers:

- `api-key`
- `nonce`
- `timestamp`
- `sign`
- `language`
- `Content-Type: application/json`

Signature model:

```text
digest = SHA256(nonce + timestamp + api_key + query_params + body)
sign = SHA256(digest + secret_key)
```

For POST requests, the exact JSON body string used for signing must be the exact JSON body sent over the wire. BruceOS should keep using compact JSON for Tax Filing POST probes.

BruceOS supports optional Spot/Tax-specific credential variables for diagnostics:

- `BITUNIX_TAX_API_KEY`
- `BITUNIX_TAX_SECRET_KEY`
- `BITUNIX_SPOT_API_KEY`
- `BITUNIX_SPOT_SECRET_KEY`

If these are absent, BruceOS falls back to the default shared Bitunix key variables. Logs must show only masked keys and source variable names, never secrets.

## Ledger Interpretation Rules

History Positions ledger rows:

- `realized_closed_position_pnl`: use `realizedPNL` exactly as Bitunix provides it.
- `trading_fee`: use `fee` as a cost that reduces account movement.
- `funding`: use `funding` with the sign Bitunix provides.
- Preserve duplicate protection with `positionId` when available.
- Use deterministic hashes only when an exchange ID is unavailable.

Tax/account activity diagnostic rows:

- `incomingAmount - outgoingAmount - abs(feeAmount)` is a diagnostic net movement estimate.
- Deposits should generally be positive.
- Withdrawals should generally be negative, including any fee cost.
- Transfers may net to zero when both incoming and outgoing are present.
- Do not mix Tax Filing records into the authoritative ledger until live validation proves category coverage and signs.

## Known Gaps

- No official futures general account-flow ledger endpoint has been found yet.
- Tax Filing may be the right source for account movements, but this is not proven live for Bruce's account.
- The Tax endpoint may include categories that are tax/export concepts rather than direct balance movements.
- Starting balance cannot be externally verified until account-flow records are validated and promoted.
- Trade fills remain insufficient for daily realized accounting because settled P&L, funding, and fees are position-level in the current model.

## Validation Plan

1. Run `borun` with Bruce's credentialed Bitunix environment.
2. Select one America/Chicago calendar day that has known mobile-app activity.
3. Compare `account_activity_records` against the mobile Bitunix activity screen:
   - deposits
   - withdrawals
   - transfers
   - fee rows
   - rewards/bonuses/rebates
4. Confirm Tax Filing signs and categories for that day.
5. Decide which categories can be promoted from diagnostic storage into `ledger_transactions`.
6. Only after that, build Telegram reporting on top of trusted accounting output.

## Source URLs

- Futures API docs: `https://www.bitunix.com/api-docs/`
- Futures account: `https://www.bitunix.com/api-docs/futures/account/get_single_account.html`
- Futures history positions: `https://www.bitunix.com/api-docs/futures/position/get_history_positions.html`
- Futures history trades: `https://www.bitunix.com/api-docs/futures/trade/get_history_trades.html`
- Futures sign: `https://www.bitunix.com/api-docs/futures/common/sign.html`
- Spot API docs: `https://www.bitunix.com/api-docs/spots/en_us/`
- Spot Tax Filing: `https://www.bitunix.com/api-docs/spots/en_us/tax-filing/`
- Spot Tax type codes: `https://www.bitunix.com/api-docs/spots/en_us/tax_data_type_codes/`
- Official GitHub demo repo: `https://github.com/BitunixOfficial/open-api`
