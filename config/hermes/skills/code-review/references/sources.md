# Sources

| Source | URL | Used for |
| --- | --- | --- |
| Google eng-practices: what to look for in a code review | https://google.github.io/eng-practices/review/reviewer/looking-for.html | The axes: design, functionality, complexity (incl. over-engineering), tests, naming, comments, style, documentation |
| Google eng-practices: the standard of code review | https://google.github.io/eng-practices/review/reviewer/standard.html | Approve when overall code health improves, not at perfection; `Nit:` prefix; facts over opinions; every line read |
| Google eng-practices: review introduction | https://google.github.io/eng-practices/review/ | The seven things a review should look at, in one list |
| SmartBear, best practices for peer code review (Cisco study) | https://smartbear.com/learn/code-review/best-practices-for-peer-code-review/ | 200–400 LOC per review; defect detection falls beyond 400 |
| The right size for a code review (secondary) | https://www.ruzora.com/blog/the-right-size-for-a-code-review | 200–400 lines in under 60–90 minutes; review catches most defects before QA at a fraction of production cost |
| OWASP Top 10:2021 | https://top10.owasp.org/2021/ | The security categories used in the security-focused lens |
| OWASP ASVS | https://owasp.org/projects/asvs | Requirements list for secure development, referenced by the security lens |

Code-level rules referenced rather than duplicated: naming, function shape, duplication and
refactoring live in the `clean-code` skill; test levels and coverage reasoning live in
`software-testing`; merge and release mechanics live in `project-engineering` and the `github`
skill.
