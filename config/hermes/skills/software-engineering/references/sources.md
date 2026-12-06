# Sources

What each claim in this skill rests on. Primary or canonical sources only; where a
secondary page was read, it is marked as such.

## Standards and bodies of knowledge

| Source | URL | Used for |
| --- | --- | --- |
| SWEBOK Guide v4.0a, IEEE Computer Society (ed. H. Washizaki, 2024, revised 2026) | https://www.computer.org/education/bodies-of-knowledge/software-engineering | The 18 knowledge areas and their scope; v4 added Architecture, Operations and Security and folded Agile/DevOps into almost every KA |
| SWEBOK v4 topic index | https://www.computer.org/education/bodies-of-knowledge/software-engineering/topics | KA titles quoted in `SKILL.md` |
| SWEBOK v4 PDF | https://ieeecs-media.computer.org/media/education/swebok/swebok-v4.pdf | Definition of a KA; the KAs 1-15 vs foundations 16-18 split |
| ISO/IEC/IEEE 12207:2017 | https://www.iso.org/standard/63712.html | Software life-cycle process framework |
| ISO/IEC 12207 overview (secondary) | https://en.wikipedia.org/wiki/ISO/IEC_12207 | The four process groups: agreement, organizational project-enabling, technical management, technical |
| ISO/IEC 25010:2023 product quality model | https://www.iso.org/standard/78176.html | The nine quality characteristics and the idea that they seed requirements, design objectives, test objectives and acceptance criteria |
| ISO/IEC 25010:2023 text (secondary PDF) | https://previewnorm.com/iec/ISO%20IEC%2025010-2023%20PDF.pdf | The nine characteristics by name: functional suitability, performance efficiency, compatibility, interaction capability, reliability, security, maintainability, flexibility, safety; modularity as a maintainability subcharacteristic |
| SemVer 2.0.0 | https://semver.org/ | MAJOR/MINOR/PATCH rules and pre-release/build metadata |
| OWASP Top 10:2021 | https://top10.owasp.org/2021/ | The ten risk categories |
| OWASP Top 10 cheat sheet index | https://cheatsheetseries.owasp.org/IndexTopTen.html | Category ids A01-A10 and their names |

## Practice references

| Source | URL | Used for |
| --- | --- | --- |
| Agile Manifesto, principles | https://agilemanifesto.org/principles.html | Early and continuous delivery, welcome change, frequent delivery, working software as measure, sustainable pace, technical excellence, simplicity, reflection |
| Agile Alliance, manifesto and 12 principles | https://www.agilealliance.org/agile101/12-principles-behind-the-agile-manifesto/ | The four values as preferences, not absolutes |
| The Practical Test Pyramid (H. Vocke, on martinfowler.com) | https://martinfowler.com/articles/practical-test-pyramid.html | Layers (unit / service / UI, end-to-end), the ice-cream-cone anti-pattern, "if a high-level test finds a bug add a lower-level one", push tests down, E2E flakiness |
| Test Pyramid (M. Fowler) | https://martinfowler.com/bliki/TestPyramid.html | Cohn's origin, subcutaneous tests, high-level tests as second line of defence |
| Google eng-practices: what to look for in a code review | https://google.github.io/eng-practices/review/reviewer/looking-for.html | Design, functionality, complexity (incl. over-engineering), tests, naming, comments, style, documentation |
| Google eng-practices: the standard of code review | https://google.github.io/eng-practices/review/reviewer/standard.html | Approve when the change improves overall code health; "Nit:" for optional remarks; facts over opinions |
| DORA four keys (Google Cloud) | https://cloud.google.com/blog/products/devops-sre/using-the-four-keys-to-measure-your-devops-performance | Deployment frequency and lead time as velocity; change failure rate and time to restore as stability |
| DORA metrics (GitLab docs) | https://docs.gitlab.com/user/analytics/dora_metrics/ | Operational definitions of the four measures |
| Trunk-based development | https://trunkbaseddevelopment.com/short-lived-feature-branches/ | Short-lived branches, merge to trunk, release branches cut just in time |
| Trunk-based development (Atlassian) | https://www.atlassian.com/continuous-delivery/continuous-integration/trunk-based-development | Required practice for CI/CD |
| AWS DevOps guidance: short-lived branches | https://docs.aws.amazon.com/wellarchitected/latest/devops-guidance/dl.scm.2-keep-feature-branches-short-lived.html | The same rule from a vendor-neutral well-architected angle |
| The Twelve-Factor App | https://12factor.net/ | The twelve factors |
| Twelve-Factor summary (secondary) | https://encore.dev/articles/twelve-factor-app | The factor list in one place |
| Documenting Architecture Decisions (M. Nygard, 2011) | https://www.cognitect.com/blog/2011/11/15/documenting-architecture-decisions | ADR sections: title, context, decision, status, consequences; sequential numbering; superseded, not deleted; stored in the repo |
| ADR templates | https://adr.github.io/adr-templates/ | Nygard's template as the default |
| C4 model | https://c4model.com/ | Context, container, component, code; notation independence |
| C4 model (secondary) | https://en.wikipedia.org/wiki/C4_model | The four levels in one paragraph |
| Google SRE book: service level objectives | https://sre.google/sre-book/service-level-objectives/ | SLI/SLO/SLA distinction; error budget; 100% is the wrong target |
| Google SRE workbook: implementing SLOs | https://sre.google/workbook/implementing-slos/ | Error budget policy, good-events/total-events SLIs, cost of each extra nine |
| Ward Cunningham on the debt metaphor | https://cmdev.com/papers/debt-metaphor/ | Debt as misalignment with understanding; interest paid by every later change; repayment by refactoring |
| Technical Debt (M. Fowler) | https://martinfowler.com/bliki/TechnicalDebt.html | Interest per change, gradual repayment, hotspots, the metaphor misused to justify neglect |
| Technical debt (Agile Alliance, secondary) | https://agilealliance.org/introduction-to-the-technical-debt-concept/ | Principal vs interest, sources of debt |
| INVEST (Bill Wake, 2003) | https://en.wikipedia.org/wiki/INVEST_(mnemonic) | The six readiness criteria |
| INVEST (Agile Alliance) | https://www.agilealliance.org/glossary/invest/ | Origin and the SMART pairing for tasks |
| Cone of Uncertainty (Construx / S. McConnell) | https://www.construx.com/books/the-cone-of-uncertainty/ | 2x-4x error when committing at initial concept |
| Cone of Uncertainty (McConnell paper) | https://athena.ecs.csus.edu/~buckley/CSc231_files/McConell_ConeofUncertainty.pdf | Narrowing during the first 20-30% of calendar time |

## Classic works referenced by name, not quoted

GoF design patterns; E. Evans, *Domain-Driven Design*; M. Fowler, *Refactoring*; K. Beck,
*Extreme Programming Explained* and TDD by Example; B. Boehm's spiral model and cost-of-change
data; F. Brooks, *The Mythical Man-Month*; M. Conway, "How Do Committees Invent?"; N. Forsgren
et al., SPACE framework; M. Skelton and M. Pais, *Team Topologies*; N. Humble and D. Farley,
*Continuous Delivery*; D. G. Reinertsen, *Principles of Product Development Flow*
(cost of delay, WIP, Little's law).

Quote them only when the exact wording matters; otherwise cite the practice and say which
source it comes from, as the references do.
