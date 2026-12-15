# Site Stress Tester

Telegram bot for authorized website load testing. Domain ownership is proven with a DNS TXT record before a test can run.

## Current implementation

- Telegram webhook with `/start`, `/verify`, `/confirm`, `/test`, and `/status`.
- HTTPS homepage check only.
- DNS ownership proof and public-address validation.
- Current generator profile: **1 request/second for 60 seconds, up to 5 virtual users**.
- A single Render web service and one k6 generator.

This is a small validation build. It is **not** a 10,000–50,000 public-IP network and must not be marketed as one.

## Product target (not yet provisioned)

The intended product roadmap is documented in [docs/scale-plan.md](docs/scale-plan.md). It covers staged 10k/30k/50k session tests, 6–70 second variable session dwell, controlled worker fleets, and IP inventory accounting for authorized cloud egress addresses.

**No 10k–50k IP pool currently exists.** Unique public IPs require separately provisioned, documented cloud egress addresses; rotating anonymous/residential proxies is not part of this design. A test must stop if it cannot meet the customer's approved scope and infrastructure limits.

## Advertising tests

The service may test page performance and the loading/rendering of approved test-ad units or sandbox creatives. It does not automate clicks, impressions, or revenue generation on live paid ads. Revenue comparisons must use real reporting data supplied by the ad platforms.

## Safety and scope

- Only domains the customer owns or is explicitly authorized in writing to test.
- DNS ownership proof is required for every domain.
- No stealth, CAPTCHA bypass, proxy rotation, or evasion of rate limits.
- Tests require an agreed target, time window, request rate, concurrency ceiling, and stop conditions.
- Never run a high-volume test against a production site without provider approval and monitoring.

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
