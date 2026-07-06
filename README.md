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

Send the concise Telegram partner report once:

```bash
botrun
```

The Bitunix agent stores trade history in `runtime/data/bitunix.db`.

## Telegram Partner Report

Add these values to `agents/bitunix/.env` or the shell environment:

```bash
TELEGRAM_BOT_TOKEN=your_bot_token
TELEGRAM_CHAT_ID=your_chat_id
```

The one-shot `botrun` command sends Today, Yesterday, 7 Days, and 30 Days partner-settlement numbers. Withdrawals are shown as unavailable until Bitunix Tax/account activity access is resolved.
