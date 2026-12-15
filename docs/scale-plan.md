# Scale roadmap and test specification

## Goal

Build a paid, permission-based website performance testing service. The customer enters a domain, proves control, selects a test profile, and receives a report.

The long-term throughput target is **up to 1,000,000 simulated sessions per 24-hour test window**. This is a roadmap target, not a currently available capacity claim. Milestone profiles are 10,000, 30,000, 50,000, 100,000, 500,000, and 1,000,000 sessions per day. Each profile must be enabled only after measured staging acceptance tests and infrastructure approval.

Daily session count, concurrent sessions, arrival rate, request rate, duration, and unique egress IP count are separate quantities and must be displayed separately. A million sessions per day does not mean a million concurrent sessions or a million unique IP addresses.

## Session behavior

- Each simulated browser session has a configurable think/dwell interval randomly selected between 6 and 70 seconds.
- Session dwell is separate from arrival rate, concurrency, request rate, and number of unique egress IPs. The UI and reports must show these as different quantities.
- The load script must use test pages and approved paths only. It must not click live paid advertisements or manufacture paid impressions.
- Ad placement testing uses sandbox creatives, publisher test mode, or a customer-provided non-billable test endpoint.

## IP address accounting

The requested target is distinct public source IPs, with no reuse across completed test runs. The first rollout target is to validate a small, explicitly provisioned fleet; higher IP counts require dedicated cloud workers with documented static egress addresses and provider permission for load testing.

Required inventory fields:
- provider and region;
- worker identifier;
- assigned public egress IP;
- allocation/lease identifier and validity period;
- first and last use timestamps;
- test/job identifier;
- status (available, reserved, used, retired).

Before a job starts, the scheduler must reserve enough eligible addresses transactionally. A unique database constraint must prevent reuse. If the inventory is insufficient, the job must be rejected before sending traffic. Do not silently substitute shared, residential, rotating, or anonymous proxies. Cloud providers may recycle addresses after release; therefore a permanent global no-reuse guarantee is only possible while the operator retains exclusive control of the address allocation and its history.

## Distributed architecture (future phase)

1. Telegram/API control plane validates ownership, scope, schedule, and limits.
2. Durable queue stores an approved job and immutable test plan.
3. Scheduler reserves workers and unique egress IP inventory.
4. Workers run a bounded k6/browser scenario from approved cloud regions.
5. A central collector stores metrics and per-worker status.
6. Reporter produces throughput, latency percentiles, errors, concurrency, region breakdown, and actual egress-IP count.

Workers must have hard ceilings, a global kill switch, per-customer quotas, and automatic cancellation at the end of the approved window. Workers must not be able to accept arbitrary targets or arbitrary URLs from users.

## Required customer approval and safeguards

- DNS TXT ownership challenge plus confirmation of written authorization for the selected test window.
- Customer-approved target hostnames and paths; no third-party ad networks as load targets.
- Explicit maximum arrival rate, concurrency, duration, and request budget.
- Provider approval for the planned traffic volume and regions.
- Stop conditions for elevated 5xx rates, latency, resource exhaustion, or customer cancellation.
- No CAPTCHA bypass, stealth behavior, or evasion of target/provider controls.

## Delivery phases

### Phase 0 — current repository validation
Fix and test the current webhook, domain validation, k6 invocation, job persistence, and deployment configuration. Do not enable large tests.

### Phase 1 — controlled single-region testing
Add queue-backed jobs, a bounded worker, customer-configurable low/medium profiles, live cancellation, and complete reports. Validate only against a dedicated staging site.

### Phase 2 — distributed workers
Provision a small number of dedicated cloud workers with static egress IPs. Validate inventory reservation, uniqueness, monitoring, and stop behavior.

### Phase 3 — capacity expansion
Increase worker count only after provider approval, measured capacity tests, budget approval, and successful safety checks. The daily session milestones (10k through 1m) are acceptance targets, not default launch settings.

## Advertising measurement

Allowed:
- measure page load and approved test creative load time;
- verify sandbox/test-ad rendering and layout;
- compare actual platform revenue metrics (for example RPM/eCPM) from real reporting exports.

Not included:
- automated clicks on live paid ads;
- artificial paid impressions or revenue simulation;
- claiming simulated sessions are real human visitors or valid ad traffic.

## Launch gate

Do not advertise or enable any high-volume capacity until the worker fleet, unique egress inventory, queue, monitoring, provider approval, and staging validation have all been demonstrated with recorded test evidence.
