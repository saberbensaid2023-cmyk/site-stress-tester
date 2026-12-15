# Site Stress Tester

Telegram bot for authorized, low-rate website load checks. Domain ownership is proven with a DNS TXT record before any test.

## Safety and scope
- HTTPS homepage only; no custom paths, ports, redirects, proxy rotation, or stealth.
- DNS ownership proof is required for every domain.
- Public IP DNS validation is performed before testing.
- Fixed conservative profile: 1 request/second for 60 seconds, max 5 virtual users.
- This is a basic health/load check, **not** a distributed 5,000–30,000-IP test or a DDoS simulator.
- Use only on systems you own or have explicit written permission to test.

## Deploy
1. Create a Telegram bot with BotFather; keep its token secret.
2. Deploy this repository to Render using render.yaml.
3. Set TELEGRAM_BOT_TOKEN in Render environment variables.
4. Set PUBLIC_BASE_URL to the deployed HTTPS URL.
5. Review the Render plan and disk cost before approving deployment.
6. Check /health, then send /start to your bot.

## Commands
- /start — instructions
- /verify example.com — generate DNS TXT ownership challenge
- Add the TXT record at _site-stress.example.com
- /confirm example.com — verify ownership
- /test example.com — run the fixed safe test
- /status — latest test status

## Local development
Python 3.12 and k6 are required.
```bash
cp .env.example .env
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 10000
```

## Limitations
Single Render instance and single load generator. No proxy pool, no IP uniqueness claims, no multi-region workers, no billing, and no guarantee of production capacity measurement. Larger authorized tests require a dedicated platform, documented scope, coordinated rate limits, and infrastructure monitoring.
