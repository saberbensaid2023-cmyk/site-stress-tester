# Site Stress Tester

Telegram bot for permission-based website performance testing. A customer must prove control of a domain with a DNS TXT challenge before the bot can run a test.

## Current implementation

- Telegram webhook commands: `/start`, `/verify`, `/confirm`, `/test`, and `/status`.
- HTTPS homepage request only.
- DNS ownership proof and public-address validation.
- Conservative first-stage k6 profile: **up to 5 virtual users for 70 seconds**, with a random 6–70 second think-time between requests.
- One Render web service and one local k6 generator.

This is a small validation build. It is **not** a distributed load-testing fleet and must not be marketed as having 10,000, 50,000, or 1,000,000 sessions/IPs.

## Capacity roadmap

The long-term planning target is up to **1,000,000 simulated sessions in a 24-hour test window**. This is a target for staged engineering and acceptance testing, not current capacity. Daily session count, concurrent users, arrival rate, request rate, test duration, and unique source IP count are different measurements.

See [docs/scale-plan.md](docs/scale-plan.md) for the architecture, phased rollout, safeguards, and IP inventory requirements. No large-scale worker fleet or unique-IP pool currently exists.

## Advertising tests

The service can measure page performance and load approved sandbox creatives or publisher test-mode ad units. It does not automate clicks or paid impressions on live ads, and it does not fabricate revenue. Revenue comparisons must use real reporting data supplied by the ad platforms.

## Safety and scope

- Only domains the customer owns or is explicitly authorized in writing to test.
- DNS ownership proof is required for every domain.
- No stealth, CAPTCHA bypass, anonymous/residential proxy rotation, or evasion of rate limits.
- Tests require an agreed target, time window, request rate, concurrency ceiling, and stop conditions.
- Never run a high-volume test against production without provider approval and monitoring.
- The current profile remains deliberately small until staging tests and operational safeguards are validated.

## Deploy

1. Create a Telegram bot with BotFather; keep its token secret.
2. Deploy this repository to Render using `render.yaml`.
3. Set `TELEGRAM_BOT_TOKEN` in Render environment variables.
4. Set `PUBLIC_BASE_URL` to the deployed HTTPS URL.
5. Review the Render plan and disk cost before approving deployment.
6. Check `/health`, then send `/start` to your bot.

## Local development

Python 3.12 and k6 are required.

```bash
cp .env.example .env
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 10000
```

## Current limitations

Single instance, single load generator, no distributed workers, no IP inventory, no billing, and no production-scale validation. The roadmap is a design target, not a claim that the capacity is already available.
