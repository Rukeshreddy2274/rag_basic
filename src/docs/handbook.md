# DocuMind Product Requirements (Week 1 draft)

**Status:** Draft for review  
**Owner:** Project author  
**Version:** 0.1  
**Last updated:** 2026-10-30

## 1. Product statement

DocuMind is a cited study and interview copilot for SDE + AI engineering. It helps its owner learn, retrieve and practice against a curated corpus spanning DSA in Java, HLD, LLD, SQL, data engineering, AWS, GCP and AI engineering.

## 2. Problem and users

Study notes and technical references are scattered across sources. Generic chat answers may be unsupported, and generated code may not run. DocuMind should make the source of each answer visible and verify executable Java or SQL examples in constrained sandboxes.

**Initial user:** the project author.  
**Later users:** an opt-in cohort of learners preparing for SDE + AI roles. User counts and launch dates are targets, not current facts.

## 3. Goals

1. Answer domain questions with citations to licensed sources or the author's own notes.
2. Filter retrieval by subject, topic, difficulty and planner week.
3. Execute supported SQL and Java examples in isolated, resource-limited sandboxes.
4. Measure answer quality, latency, cost, reliability and safety before expanding access.
5. Demonstrate production engineering through versioned APIs, tests, observability, runbooks, SLO reports and incident reviews after deployment.
6. Map each planner week to a concrete build or learning artifact.

## 4. Non-goals for the first release

- Training a foundation model.
- Reproducing or hosting copyrighted books, courses, problem statements or documentation.
- Running arbitrary user code with network access.
- Automatically treating generated answers as correct without citations or verification.
- Claiming production readiness, users, or measured results before they exist.
- Deploying production on both AWS and GCP; initial production target is GCP, with AWS used for a backup and learning lab.

## 5. Initial user stories

| ID | As a user, I want to... | Acceptance criterion |
|---|---|---|
| US-01 | Ask a question about a supported topic | The answer includes source citations, or clearly abstains when evidence is insufficient. |
| US-02 | Restrict an answer to a domain or topic | Retrieved chunks satisfy the requested metadata filters. |
| US-03 | Check a SQL example | The query runs against a synthetic, read-only schema with execution limits. |
| US-04 | Check a Java example | The code compiles and runs in an isolated container with CPU, memory and time limits. |
| US-05 | Review answer quality | An evaluation report records the dataset version, metrics and model/prompt versions. |
| US-06 | Review a service incident | A runbook and blameless postmortem document impact, cause and follow-up actions. |

## 6. Functional requirements

- Corpus entries carry source URL, license, subject, topic, difficulty, planner week and last-verified date.
- Retrieval supports metadata filters and source-level citations.
- The service exposes a versioned `/v1` API with a health/readiness check.
- SQL and Java execution is opt-in, sandboxed and bounded; no sandbox has network access.
- Every LLM request records model and token/cost metadata without retaining unredacted sensitive content.
- A human can disable agent tools and model variants through configuration/feature flags.

## 7. Quality and operational requirements

These are **proposed targets**, not measured results. Review them with users before promising them externally.

| Measure | Initial target | Measurement |
|---|---|---|
| Availability | 99.5% over a rolling 30-day window after public beta | Successful valid API requests / valid API requests |
| Answer latency | `/v1/ask` p95 < 3 seconds, excluding sandbox execution | Server-side request histogram |
| Streaming | Time to first token p95 < 1 second when streaming is implemented | Server-side streaming histogram |
| Answer grounding | RAGAS faithfulness >= 0.85 on a versioned golden set | Nightly evaluation; human review of regressions |
| Ingestion reliability | >= 99% successful scheduled ingestion jobs | Successful jobs / attempted jobs |
| Query cost | < USD 0.01 per query | Provider cost plus attributable infrastructure cost |
| Sandbox safety | Zero network access and zero execution beyond configured resource limits | Automated negative tests and security review |
| Recovery | RPO <= 24 hours; RTO <= 4 hours | Quarterly restore drill after backups exist |

### Service commitment

For a free beta, the initial public commitment is a status-page notice for a material outage and an incident summary within five business days. There are no financial service credits. Do not advertise this commitment until monitoring, alerting and response procedures are operational.

### Error-budget policy (draft)

- More than half of the 30-day error budget remains: normal releases.
- Less than half remains: use a canary for risky changes.
- Budget exhausted: pause feature releases and prioritize reliability until the window recovers.
- A single incident consuming more than 20% of the budget triggers a blameless review.

## 8. Security, privacy and content

- Use only licensed, public sources or author-created notes and code. Store license and source metadata with each chunk.
- Link to copyrighted material instead of ingesting it.
- Never ingest employer data or secrets.
- Redact personal data from logs before persistence; document retention and deletion behavior before beta.
- Enforce authentication, rate limits, least privilege and audit logging before public access.
- Run SQL with a read-only role and statement timeout. Run Java in a no-network container with CPU, memory and wall-time limits.
- Treat retrieved documents and user text as untrusted input; test prompt-injection defenses before enabling tools.

## 9. Success criteria for Week 1

- A sample of 10 job postings is linked and summarized without reproducing their text.
- The planner's 22 skills are mapped to job signals, DocuMind evidence and a personal rating that remains blank until the owner supplies it.
- Path B and the SDE + AI domain are recorded as decisions.
- A 52-week, 12-month roadmap is documented.
- The initial product scope and draft SLOs are recorded.
- The Week 1 learning log records decisions, assumptions and open questions.

## 10. Assumptions and open questions

- The planner chooses Path B (AI Engineer) and a 12-month timeline.
- The project domain is SDE + AI, including Java DSA, system design, SQL, data engineering and AWS/GCP.
- The current job sample is an initial web-research snapshot, not a statistically representative labor-market study.
- Candidate location/work authorization and current experience details have not been provided; keep them as explicit inputs before finalizing target jobs or resume language.
