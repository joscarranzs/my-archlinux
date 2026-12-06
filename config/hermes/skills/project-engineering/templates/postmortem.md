# Incident <date>: <user-visible symptom>

- Severity: <S1 total outage | S2 degraded | S3 minor>
- Duration: <detected at> — <mitigated at> (<total>)
- Impact in user terms: <who could not do what, how many, for how long>

## Timeline

One line per event, consistently in one timezone. Decisions included, not just symptoms.

- 10:02 deploy <sha> reached production
- 10:07 error rate 0.1% -> 14%, alert fired
- 10:11 rollback started
- 10:19 error rate back to baseline

## What happened

A neutral account of the mechanism, with the components named. No person is the subject of these
sentences.

## Contributing causes

- <cause> — <how it contributed>
- <cause that made it worse: slow detection, missing rollback, noisy alert>

## What worked and what did not

- Worked: <detection, rollback, runbook, the person who noticed>
- Did not: <the gap>

## Actions

| Action | Owner | Due | Ticket |
| --- | --- | --- | --- |
|  |  |  |  |

Every action has an owner and a date and lands in the backlog. An action without a ticket did
not happen.

## Blameless note

The goal is a system where this mistake is survivable, not a person to blame. If one mistake
caused an outage, the finding is "the system trusted a single mistake".
