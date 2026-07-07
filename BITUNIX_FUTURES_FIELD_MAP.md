# Bitunix Futures Field Map

Snapshot date: 2026-07-07

## Purpose

This document maps official Bitunix Futures API fields to BruceOS accounting concepts. It is the canonical field-reference document for deciding which Bitunix Futures data can be authoritative, diagnostic, live-state-only, or unavailable.

No product accounting behavior is changed by this document.

## Primary sources reviewed

- Official Bitunix Futures API Introduction: `https://www.bitunix.com/api-docs/futures/common/introduction.html`
- Official Bitunix Futures Get Single Account: `https://www.bitunix.com/api-docs/futures/account/get_single_account.html`
- Official Bitunix Futures Get History Positions: `https://www.bitunix.com/api-docs/futures/position/get_history_positions.html`
- Official Bitunix Futures Get History Trades: `https://www.bitunix.com/api-docs/futures/trade/get_history_trades.html`
- Official Bitunix Futures WebSocket documentation: `https://www.bitunix.com/api-docs/futures/websocket/prepare/WebSocket.html`
- Official Bitunix Futures private Balance Channel: `https://www.bitunix.com/api-docs/futures/websocket/private/Balance%20Channel.html`
- Official Bitunix Futures CopyTrading Asset Query and transfer pages.
- Official Bitunix open-api GitHub repository: `https://github.com/BitunixOfficial/open-api`

## Classification rules

- Authoritative: suitable for BruceOS ledger/accounting calculations.
- Diagnostic: useful for inspection, reconciliation, or debugging, but not the canonical ledger source.
- Live state: current account or stream state, useful for status and future monitoring, but not a historical ledger.
- Action endpoint: changes state but does not provide historical accounting records.
- Unavailable: not exposed by the documented Futures endpoints reviewed here.

## Endpoint inventory

| Area | Endpoint or channel | Type | Useful fields | BruceOS classification | Notes |
|---|---|---|---|---|---|
| API Introduction | Futures REST API | REST metadata | private request headers, REST domain, request format | Infrastructure | Confirms signed private Futures REST access and the Futures REST domain. |
| Single Account | `GET /api/v1/futures/account` | REST private | `marginCoin`, `available`, `frozen`, `margin`, `transfer`, `positionMode`, `crossUnrealizedPNL`, `isolationUnrealizedPNL`, `bonus` | Live state | Good for current account status, not historical account movement. |
| History Positions | `GET /api/v1/futures/position/get_history_positions` | REST private | `positionId`, `symbol`, `maxQty`, `entryPrice`, `closePrice`, `side`, `marginMode`, `positionMode`, `leverage`, `fee`, `funding`, `realizedPNL`, `ctime`, `mtime` | Authoritative for settled realized trading activity | Best source for closed-position PnL, total position fee, and total funding. Docs state `realizedPNL` excludes funding fee and transaction fee. |
| History Trades | `GET /api/v1/futures/trade/get_history_trades` | REST private | `tradeId`, `orderId`, `symbol`, `qty`, `price`, `side`, `fee`, `realizedPNL`, `ctime`, `positionId` | Diagnostic | Fill-level detail is useful for reconciliation, but position-level history is cleaner for authoritative settled position accounting. |
| WebSocket Private Balance | private balance channel | WebSocket private | `coin`, `available`, `frozen`, `isolationFrozen`, `crossFrozen`, `margin`, `isolationMargin`, `crossMargin`, `expMoney` | Live state | Useful for future live monitoring. It is not historical backfill. |
| WebSocket Private Position | private position channel | WebSocket private | position updates | Live state / future monitoring | Could support future live status, but this issue did not classify it as historical ledger backfill. |
| CopyTrading Asset Query | `GET /api/v1/cp/asset/query` | REST private | `available`, `maxTransfer` | Live state / specialized copy-trading asset state | Not a general historical ledger. |
| CopyTrading Transfer to Subaccount | copy-trading transfer action | REST private POST | `amount`, `assetType` request fields | Action endpoint | Creates a transfer action but does not provide historical transfer records. |
| CopyTrading Transfer to Main Account | copy-trading transfer action | REST private POST | `amount`, `assetType` request fields | Action endpoint | Creates a transfer action but does not provide historical transfer records. |
| Spot Tax Filing | Spot/Tax endpoint, not Futures | REST private POST | broad tax/account activity categories when authorized | Candidate external account-flow ledger | Current live validation returned `OPEN_API_KEY_NO_AUTHORITY`. This is outside Futures and remains blocked by key authority. |

## Field mapping

| Bitunix field | Source | BruceOS meaning | Current BruceOS use | Classification | Caveats |
|---|---|---|---|---|---|
| `positionId` | History Positions | Stable closed-position identifier | Used as source id for derived ledger records | Authoritative key | Stable enough for de-duplication when combined with category. |
| `symbol` | History Positions, History Trades | Market/instrument | Used in reports by symbol | Authoritative for settled position reports | Same symbol may appear across multiple positions. |
| `side` | History Positions, History Trades | Position/order direction | Stored and printed diagnostically | Diagnostic for accounting | PnL sign comes from PnL fields, not side inference. |
| `maxQty` | History Positions | Maximum position amount | Stored in raw record | Diagnostic | Not an account-flow amount. |
| `entryPrice` | History Positions | Average entry price | Stored in raw record | Diagnostic | Useful for review, not ledger amount. |
| `closePrice` | History Positions | Average close price | Stored in raw record | Diagnostic | Useful for review, not ledger amount. |
| `fee` | History Positions | Total transaction fee deducted during the position | Converted to `trading_fee` ledger entry | Authoritative | Docs define this as deducted transaction fees during the position. BruceOS stores it as an expense category. |
| `funding` | History Positions | Total funding fee during the position | Converted to `funding` ledger entry | Authoritative | Can be positive or negative. |
| `realizedPNL` | History Positions | Realized closed-position PnL excluding funding and transaction fee | Converted to `realized_closed_position_pnl` ledger entry | Authoritative | Must be combined with funding and fee for net result. |
| `ctime` | History Positions | Position create time | Stored in raw record | Diagnostic | BruceOS should not use create time as settlement time when `mtime` exists. |
| `mtime` | History Positions | Latest modify time | Used as settlement timestamp when present | Authoritative timestamp for current approach | Treat as settlement/close-modification time unless later evidence proves a better close time. |
| `tradeId` | History Trades | Fill identifier | Used for diagnostic trade storage | Diagnostic | Fill-level records can double count if combined with History Positions for accounting. |
| `orderId` | History Trades | Order identifier | Diagnostic | Diagnostic | Helpful for tracing fills to orders. |
| `qty` | History Trades | Fill amount | Diagnostic | Diagnostic | Not needed for realized position accounting. |
| `price` | History Trades | Fill price | Diagnostic | Diagnostic | Not needed for ledger totals. |
| `fee` | History Trades | Fill-level fee | Stored diagnostically | Diagnostic | Should not be combined with History Position fee in authoritative reports unless replacing the source strategy. |
| `realizedPNL` | History Trades | Fill-level realized PnL | Stored diagnostically | Diagnostic | Current policy avoids fill-level daily PnL as authoritative. |
| `available` | Single Account / Balance channel | Current available account amount | Printed in live status | Live state | Not historical; cannot by itself explain how balance changed. |
| `frozen` | Single Account / Balance channel | Current order-locked amount | Printed in live status | Live state | Not historical. |
| `margin` | Single Account / Balance channel | Current position margin | Printed in live status | Live state | Not historical. |
| `transfer` | Single Account | Current maximum transferable amount | Printed in live status | Live state | Not a historical transfer amount. |
| `positionMode` | Single Account / History Positions | ONE_WAY or HEDGE | Printed and stored | Diagnostic / configuration state | Important for interpreting positions, not account movement. |
| `crossUnrealizedPNL` | Single Account | Current unrealized PnL for cross positions | Printed in live status | Live state | Not realized. Do not include in settled PnL. |
| `isolationUnrealizedPNL` | Single Account | Current unrealized PnL for isolated positions | Printed in live status | Live state | Not realized. Do not include in settled PnL. |
| `bonus` | Single Account | Current Futures bonus | Printed or available from account response | Live state | Current value only; not a bonus ledger history. |
| `expMoney` | Balance channel | Experience money | Not currently used | Live state | Could support live monitoring, not historical accounting. |
| `available` | CopyTrading Asset Query | CopyTrading available asset amount | Not currently authoritative | Live state / specialized | CopyTrading-specific, not general Futures account ledger. |
| `maxTransfer` | CopyTrading Asset Query | Maximum transfer amount | Not currently authoritative | Live state / specialized | Not historical transfer activity. |

## Accounting category coverage

| Accounting category | Best documented Futures source | Status | BruceOS recommendation |
|---|---|---|---|
| Realized closed-position PnL | History Positions `realizedPNL` | Supported | Keep authoritative. |
| Trading fees | History Positions `fee` | Supported | Keep authoritative as position-level total fee. |
| Funding | History Positions `funding` | Supported | Keep authoritative. |
| Trade count | History Positions count by position / source id | Supported | Keep position-count based reporting; use trades only diagnostically. |
| Current available balance | Single Account `available` | Supported as live state | Use for status only, not ledger backfill. |
| Current frozen balance | Single Account `frozen` | Supported as live state | Use for status only. |
| Current position margin | Single Account `margin` | Supported as live state | Use for status only. |
| Current transferable amount | Single Account `transfer` | Supported as live state | Use for status only. |
| Current unrealized PnL | Single Account unrealized PnL fields | Supported as live state | Use for status only; do not mix into settled reports. |
| Bonus / experience money current state | Single Account `bonus`; Balance channel `expMoney` | Supported as live state | Use for status only until historical bonus records exist. |
| Deposits | No documented Futures historical endpoint found in reviewed Futures docs | Unavailable from Futures docs | Do not report as authoritative from Futures. |
| Withdrawals | No documented Futures historical endpoint found in reviewed Futures docs | Unavailable from Futures docs | Do not report as authoritative from Futures. |
| Transfers | CopyTrading action endpoints exist, but no general historical transfer ledger found in Futures docs reviewed | Historical account-flow unavailable from Futures docs | Do not infer historical transfers from live state. |
| Rebates | No documented Futures historical endpoint found in reviewed Futures docs | Unavailable from Futures docs | Requires another source such as authorized Tax/account activity. |
| Adjustments | No documented Futures historical endpoint found in reviewed Futures docs | Unavailable from Futures docs | Requires another source such as authorized Tax/account activity. |

## Key conclusions

1. History Positions should remain BruceOS's authoritative source for realized Futures trading activity.

The official History Positions response includes position-level `fee`, `funding`, and `realizedPNL`. The docs explicitly state that `realizedPNL` excludes funding fee and transaction fee. That matches the current BruceOS accounting model of deriving three ledger rows per closed position: realized PnL, trading fee, and funding.

2. History Trades should remain diagnostic unless BruceOS intentionally changes accounting strategy.

History Trades expose fill-level `fee` and `realizedPNL`, but using them together with History Positions would double count. They are valuable for explaining fills, partial closes, and user-visible trade detail, but they are not the best canonical settled-position ledger source while History Positions are available.

3. Single Account and Balance WebSocket data are live-state sources, not historical ledgers.

The Single Account endpoint and Balance channel explain current balances, margin, frozen funds, unrealized PnL, bonus, and experience money. They do not explain historical deposits, withdrawals, transfers, rebates, or adjustments.

4. CopyTrading transfer endpoints are action endpoints, not historical transfer ledgers.

The reviewed CopyTrading asset endpoints can query available/max-transfer state and initiate transfer actions. They do not provide a historical transfer ledger suitable for BruceOS accounting backfill.

5. The documented Futures API still does not appear to expose a general historical account-flow ledger.

For deposits, withdrawals, transfers, rebates, bonuses, and adjustments, the reviewed Futures docs do not provide an authoritative historical ledger endpoint. The blocked Spot Tax/account activity endpoint remains the best documented candidate for a richer account-flow ledger, but live validation currently shows the active key lacks authority for that endpoint.

## Recommended follow-up issues

1. Keep History Positions authoritative.

No code change needed unless later evidence contradicts this mapping.

2. Add optional live account snapshot storage.

Create a future issue to store periodic Single Account snapshots for operational visibility. These snapshots must be labeled live-state and must not be used as historical ledger backfill.

3. Investigate Bitunix Tax/account permission path.

Create a focused support/API-permission issue: determine whether the Tax Filing endpoint can be enabled for the current key, a separate Spot key, or a different account/API permission setting.

4. Add Telegram credential setup and send validation.

Once Telegram credentials are added, validate `botrun` using the existing accounting reports.

## Current BruceOS policy

Until Bitunix exposes or authorizes a historical account-flow source, BruceOS should:

- use History Positions for settled realized Futures PnL, fees, and funding;
- use History Trades only as diagnostics;
- use Single Account and Balance stream fields only as live-state/status data;
- keep deposits, withdrawals, transfers, rebates, bonuses, and adjustments unavailable in authoritative reports unless backed by a documented historical ledger source.
