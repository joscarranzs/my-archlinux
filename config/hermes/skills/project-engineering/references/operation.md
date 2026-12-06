# Operation

Once it is deployed, the question changes from "does it work" to "how do we know, and what
do we do at 3am". Operations is a knowledge area in its own right in SWEBOK v4 for exactly
this reason.

## Observability, in order of payoff

1. **Logs** — structured (key=value or JSON), one line per event, correlation id, no secrets,
   no personal data. They answer "what happened in this request".
2. **Metrics** — a few counters and latency percentiles. Averages lie; use p50/p95/p99.
3. **Traces** — only once there is more than one process; otherwise a request id in logs does
   the same job for less money.

Alert on **symptoms users feel** (error rate, latency, queue depth), never on causes (CPU).
An alert with no action trains you to ignore alerts.

## Reliability targets: SLI, SLO, error budget

- **SLI**: a quantitative measure of service — share of successful requests, latency under a
  threshold.
- **SLO**: a target for that measure over a window.
- **SLA**: the contract with consequences.
- **Error budget** = 1 − SLO: how much failure is allowed before the target breaks.

Rules that come with it:

- **100% is the wrong target.** Unreachable, and it forbids change, which is the main source of
  outages. Each extra nine costs more and is worth less to users.
- Set the SLO from what users care about; keep it tighter than any contractual promise.
- Write the **error budget policy** in advance: what stops (feature work, deploys) when the
  budget is spent, and who decides. A budget without a policy is a dashboard.

## Incidents

- **Mitigate first, diagnose second.** Roll back or disable the flag, then investigate.
- One incident commander, one channel, timestamps on every decision.
- **Blameless postmortem** (`templates/postmortem.md`): timeline, impact in user terms,
  contributing causes, what made it worse, actions with owners and dates. A single person is
  never the root cause; a system that lets one mistake become an outage is.
- Feed the actions into the backlog or the postmortem was theatre.

## Runbooks

For every operation you would improvise under pressure: deploy, rollback, restore from backup,
rotate a credential, drain a node, resync a queue. Numbered commands, expected output, and the
branch to take when it differs. A runbook never executed is a hypothesis: rehearse it once, on
purpose, and date it.

## Routine maintenance that prevents incidents

- Dependency updates on a cadence, in small batches, with the suite as the gate.
- Certificate and credential expiry tracked with a reminder well before the date.
- Disk, log growth and backup age monitored — the three boring causes of most outages.
- A restore drill on a schedule; an unrestored backup is a rumour.

## Security of the running system

- Patching is an operational process, not a project: one channel for advisories, one owner,
  one cadence. A critical advisory is an incident, not a backlog item.
- Rotate every credential you can, and have a documented path for the ones you cannot.
- Access changes when people leave. Say the mechanism out loud; do not assume it.

## Checklist

- [ ] Logs structured, metric percentiles visible, alerts tied to user symptoms.
- [ ] At least one SLO with a written error budget policy, or an explicit decision not to have
      one.
- [ ] Incident process: mitigate first, one commander, blameless postmortem with owned actions.
- [ ] Every dangerous operation has a rehearsed, dated runbook.
- [ ] A restore from backup has actually been performed recently.
- [ ] Patching cadence exists and a critical advisory has a path to action.
