# Site Stress Tester

A Telegram bot for small, permission-based website performance checks. The free operating mode runs on a computer you control; it does not require Render, a paid server, proxy services, or a payment card.

## Free mode (recommended)

The bot uses Telegram long polling, so you do not need a public server or webhook URL. Keep the computer running while you want the bot online.

1. Install Python 3.12 or newer.
2. Create a Telegram bot with @BotFather and copy its token.
3. Download this repository and open a terminal in its folder.
4. Create a virtual environment and install dependencies:

   ```bash
   python -m venv .venv
   # Windows:
   .venv\\Scripts\\activate
   # macOS / Linux:
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

5. Copy `.env.example` to `.env` and place your bot token in `TELEGRAM_BOT_TOKEN`.
6. Start the bot:

   ```bash
   python -m app.polling
   ```

7. Open your Telegram bot and send `/start`.

The database is stored locally in `./data/jobs.sqlite3`. Back up the `data` folder if you want to keep verification and test history.

## Android phone mode (Termux)

A lightweight polling mode is included for Android. Install Termux from its official F-Droid or GitHub distribution, open it, then paste this single command:\n\n```bash\npkg update -y && pkg install -y curl && bash <(curl -fsSL https://raw.githubusercontent.com/saberbensaid2023-cmyk/site-stress-tester/main/scripts/termux-setup.sh)\n```\n\nThe script installs the required packages, downloads the project, asks for your Telegram token without displaying it, checks the token with Telegram, saves it locally with private file permissions, and starts the bot. **Never send the token to anyone.**\n\nIf you prefer manual installation, follow the steps below.

```bash
pkg update -y
pkg install python git -y
git clone https://github.com/saberbensaid2023-cmyk/site-stress-tester.git
cd site-stress-tester
pip install -r requirements-android.txt
cp .env.example .env
nano .env
```

In the editor, put your Telegram token after `TELEGRAM_BOT_TOKEN=`, save with Ctrl+O, Enter, then exit with Ctrl+X. Keep the token private. Start the bot with:

```bash
python -m app.polling
```

Leave Termux running. Android may stop background processes to save battery, so this phone-only mode is not guaranteed to stay online 24/7. Do not share your bot token in chat or screenshots.

## Bot commands

- `/start` — instructions.
- `/verify example.com` — create a DNS TXT ownership challenge.
- `/confirm example.com` — confirm the TXT record.
- `/test example.com` — run the limited homepage test.
- `/status` — show the latest result.

## Current test limits

- Maximum 5 concurrent virtual users.
- Maximum test duration: 70 seconds.
- Request timeout: 10 seconds.
- Random wait between requests: 6–70 seconds.
- Homepage GET requests only; redirects are not followed.
- No proxy rotation, fabricated visits, live-ad clicks, or artificial paid impressions.

This is a small diagnostic test, not a distributed load-testing platform. It cannot generate 10,000, 100,000, or 1,000,000 real sessions or unique IP addresses. A free local run uses the internet connection and public IP of the computer running it.

## Advertising tests

The tool can measure homepage availability and response performance. It does not click live ads or create artificial paid impressions. Use the advertising platform's official test mode or sandbox creatives to verify ad rendering.

## Authorization and safety

Only test domains you own or have explicit written permission to test. The bot requires a DNS TXT ownership proof. Start with the small built-in profile and monitor the target. Do not run tests against production systems without the hosting provider's approval.

## Hosting and costs

No cloud deployment is required for free mode. Render deployment is intentionally not part of this setup: the existing Render Blueprint was not approved or deployed. Do not approve a paid Render plan if you want to keep the project at zero cost.

## Development tests

```bash
pip install -r requirements.txt
PYTHONPATH=. pytest -q
```
