# Delivery

The delivery path decides whether a change reaches a user in minutes or in a quarter. It is
engineering work, not plumbing, and it is measured.

## The four metrics (DORA)

| Metric | Definition | Group |
| --- | --- | --- |
| Deployment frequency | How often you ship to production | Velocity |
| Lead time for changes | Commit to running in production | Velocity |
| Change failure rate | Share of deploys that degrade the service | Stability |
| Time to restore service | How long recovery takes | Stability |

Velocity and stability move **together** when batch size shrinks. Big, rare, manual deploys
degrade all four, stability included. That is the whole argument for continuous delivery in
one sentence.

## Trunk-based development

Short-lived branches (hours to days) merged into trunk continuously, with unfinished behaviour
hidden behind **feature flags** instead of long branches. Release branches, when versioned
software needs them, are cut just in time and never merged back. It is a required practice for
CI: continuous integration means everyone integrates continuously.

Costs to accept: every flag has an owner and a removal date (a flag is debt), and trunk must
stay releasable — which is what the test suite is for.

## The pipeline, minimum viable

1. **One command** builds and tests locally, identical to CI.
2. **On every push**: format check, lint, tests. Red within minutes.
3. **Build once, promote many**: one artefact through environments, never rebuilt per stage.
4. **Deploy is a command**, reversible, and the rollback has been rehearsed.
5. **Migrations are forward-only**, applied by the same command, tested on a copy first.

Missing any of these is the next thing to build — before more features.

## Environments and configuration

The Twelve-Factor App is the compact reference. For a personal project the highest-value
factors:

- **Config in the environment** — litmus test: could the code be open-sourced right now without
  leaking a credential?
- **Dev/prod parity** — same service types, same backing services, close enough that "works on
  my machine" stops being a category.
- **Disposability** — fast start, clean shutdown, no state on the process.
- **Build/release/run separation** — the artefact is built once and identified by a tag.

## Release mechanics

- **Small and often** beats large and rare: a 200-line release has a small blast radius and an
  obvious cause when it breaks.
- **Flags decouple deploy from release.** Shipping code dark is how you keep trunk releasable.
- **Canary or staged rollout** when there are real users: a percentage, a wait, a comparison.
- **A rollback that has never been executed is a hypothesis.** Rehearse it, date it.
- **Record what shipped**: tag, commit sha, migration ids, flags flipped. "Whatever was on the
  branch that Tuesday" is not a version.

## Verification of the path itself

- Break the build on purpose once: does CI go red in minutes and say why?
- Deploy the same artefact twice: is it idempotent?
- Restore a backup: does the restored system actually start and serve?
- Roll back a release: how long, and does it need a data fix?

## Checklist

- [ ] Deploy is one command, reversible, and rehearsed.
- [ ] Build once, promote everywhere; artefact identified by tag and sha.
- [ ] Config lives in the environment, not in the repo.
- [ ] Migrations are forward-only and tested on a copy.
- [ ] Flags have owners and removal dates.
- [ ] The four DORA metrics have *some* measurement, even a hand-counted one.
- [ ] CI goes red within minutes on a trivial break — verified, not assumed.
