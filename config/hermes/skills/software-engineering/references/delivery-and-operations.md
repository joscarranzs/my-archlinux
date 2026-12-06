# Delivery and operations

SWEBOK v4 KA6 (Software Engineering Operations) — new in v4 precisely because running the
thing became part of engineering. This is the layer that decides whether a change reaches
a user in minutes or in a quarter.

## The four metrics that matter (DORA)

DORA's research programme settled on four measures of delivery performance, grouped as
velocity and stability:

| Metric | Definition | Group |
| --- | --- | --- |
| Deployment frequency | How often you ship to production | Velocity |
| Lead time for changes | Commit to running in production | Velocity |
| Change failure rate | Share of deploys that cause a degraded service | Stability |
| Time to restore service | How long recovery takes after a failure | Stability |

The point is not the scoreboard; it is that **velocity and stability move together** when
the batch size shrinks. Small, frequent, reversible deploys improve all four. Big, rare,
manual deploys degrade all four, including stability.

## Trunk-based development

Short-lived branches (hours to days), merged into trunk continuously, with unfinished
behaviour hidden behind **feature flags** rather than long branches. Release branches, when
needed for versioned software, are cut just in time and never merged back. It is a required
practice for CI: continuous integration means everyone integrates continuously, not that a
server runs tests on stale branches.

Consequences to accept: feature flags need an owner and a removal date (a flag is debt),
and trunk must stay releasable, which is what the test suite is for.

## The pipeline

Minimum viable CI/CD, in order of value:

1. **One command builds and runs the tests** locally, identical to CI.
2. **On every push**: formatter check, linter, tests. Red within minutes.
3. **Artifact built once** and promoted through environments — never rebuilt per
   environment (build once, deploy many).
4. **Deploy is a command**, not a checklist of manual steps, and it is reversible: a
   rollback or a revert that has been rehearsed.
5. **Database changes are forward-only migrations**, applied by the same command, tested on
   a copy before production.

If any of these is missing, that is the next thing to build — not more features.

## Environments and configuration
The Twelve-Factor App (12factor.net) is the compact reference for making an app deployable
anywhere: one codebase per app, dependencies declared explicitly, **config in the
environment** (a litmus test: could the code be open-sourced right now without leaking a
credential?), backing services as attached resources, strict build/release/run separation,
stateless processes, port binding, concurrency by process, disposability (fast start, clean
shutdown), dev/prod parity, logs as event streams, admin tasks as one-off processes.

For a personal project the highest-value factors are config-in-env, dev/prod parity and
disposability: they are what make "it worked on my machine" stop being a category.

## Observability

Three signals, in the order they pay for themselves:

1. **Logs** — structured (key=value / JSON), one line per event, with a correlation id, no
   secrets, no personal data. Logs answer "what happened in this request".
2. **Metrics** — a few counters and latency percentiles. Averages lie; use p50/p95/p99.
3. **Traces** — only when there is more than one process; otherwise logs with a request id
   do the same job for less money.

Alert on **symptoms users feel** (error rate, latency, queue depth), not on causes (CPU).
An alert that fires without an action is noise training you to ignore alerts.

## Reliability targets: SLI, SLO, error budget

From the Google SRE book: an **SLI** is a quantitative measure of service (share of
successful requests, latency under a threshold); an **SLO** is a target for that measure
over a window; an **SLA** is the contract with consequences. The **error budget** is
`1 - SLO`: the amount of failure allowed before the target breaks.

Rules that come with it:

- **100% is the wrong target.** It is unreachable and it forbids change, since change is
  the main source of outages. Each extra nine costs more and is worth less to users.
- Set the SLO from what users care about, and make it tighter than any contractual promise.
- Write an **error budget policy** in advance: what stops (feature work, deploys) when the
  budget is spent. A budget without a policy is a dashboard.

## Incidents

- **Mitigate first, diagnose second.** Roll back or disable the flag, then investigate.
- **One incident commander**, one channel, timestamps on every decision.
- **Blameless postmortem** (SRE practice): timeline, impact in user terms, contributing
  causes, what made it worse, and actions with owners and dates. No person is the root
  cause; a system that lets one mistake become an outage is the cause.
- Feed the actions back into the backlog, or the postmortem was theatre.

## Runbooks

For every operation you would have to improvise under pressure: deploy, rollback, restore
from backup, rotate a credential, drain a node. Each as numbered commands with the expected
output and the failure branch. A runbook you have never executed is a hypothesis — rehearse
it once, on purpose, and date it.

## Checklists

- [ ] Is the deploy one command, reversible and rehearsed?
- [ ] Do the four DORA metrics have *some* measurement, even a hand-counted one?
- [ ] Are branches short-lived and flags owned?
- [ ] Is config out of the code, and does dev match prod closely enough to trust?
- [ ] Are logs structured, metric percentiles visible, alerts tied to user symptoms?
- [ ] Is there an SLO with an error budget policy, or an explicit decision not to have one?
- [ ] Does every dangerous operation have a rehearsed runbook?
