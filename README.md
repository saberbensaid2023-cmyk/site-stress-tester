# Site Stress Tester

A free, conservative Telegram bot for a small, permission-based HTTP homepage diagnostic. It runs from a computer or Android phone you control; no Render deployment or paid proxy service is required.

## Android (Termux)

Use the existing Termux installation and repository. The setup script is:

```bash
pkg update -y && pkg install -y curl && bash <(curl -fsSL https://raw.githubusercontent.com/saberbensaid2023-cmyk/site-stress-tester/main/scripts/termux-setup.sh)
```

The script installs dependencies, asks for the Telegram bot token privately, validates it with Telegram, and starts polling. Never share the token in chat or screenshots.

If the bot is already installed, do not repeat setup. To update the existing checkout after stopping the running process with Ctrl+C:

```bash
cd ~/site-stress-tester
git pull --ff-only
python -m app.polling
```

The exact folder may differ if you cloned the repository elsewhere. The local `.env` file and SQLite database are not replaced by a normal `git pull`.

## Commands

- `/start` — show instructions.
- `/authorize example.com` — record your statement that you have permission. This is not technical proof of ownership or hosting-provider approval.
- `/test example.com` — run the conservative 70-second homepage diagnostic.
- `/plan 50000 24` — calculate an HTTP request schedule only; sends no traffic.
- `/testplan example.com 50000 24` — paced HTTP diagnostic for a self-hosted target only, and only with explicit hosting-provider approval. Blogger-hosted `blogspot.*` domains are blocked.
- `/stop` — stop a running scheduled diagnostic.
- `/status` — show the latest result.

## Current safety limits

- Up to 5 concurrent direct HTTP requests.
- Maximum duration: 70 seconds.
- Request timeout: 10 seconds.
- Homepage GET only; redirects are not followed.
- The test stops if the server responds with HTTP 403, 429, or 5xx.
- No proxy rotation, IP-hopping, fabricated browser sessions, live-ad clicks, or artificial paid impressions.

This is a small diagnostic check, not a distributed load-testing platform. An HTTP request is not the same as a real browser session or a unique visitor. A result from five concurrent requests cannot prove that a site can handle tens of thousands of visitors.

## Important hosting note

For a Blogger-hosted site, the blog owner does not control Google's hosting infrastructure. Keep this built-in diagnostic small. Do not increase traffic volume or run a large test unless the hosting provider's terms and approval explicitly permit it. The tool does not promise unique IP addresses or Analytics sessions.

## Advertising

The tool does not click live ads or generate paid impressions. Use the advertising platform's official test mode or sandbox creatives to check ad rendering.

## Development

```bash
pip install -r requirements.txt
PYTHONPATH=. pytest -q
```
