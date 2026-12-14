# GH-600 Learning Track (hands-on with `rag_basic`)

Goal: pass **Exam GH-600: Developing in Agentic AI Systems** (credential: *GitHub Certified: Agentic AI Developer*) by doing each skill on this repo.

- Course: [GH-600T00-A](https://learn.microsoft.com/en-us/training/courses/gh-600t00)
- Study guide: <https://aka.ms/GH600-StudyGuide>
- Exam: 120 minutes, proctored, pass score 700. Practice UI: <https://ghcertdemo.starttest.com/>

## Accounts

| Purpose | Account |
|---|---|
| Repo hosting (this repo) | `Rukeshreddy2274` on GitHub |
| Copilot in VS Code | Wipro Copilot account |

The cloud **Copilot coding agent** works only on repos that the Copilot-licensed account can access. If it can't reach this repo, do the same exercise locally with Copilot Agent mode and review the diff yourself.

---

## Course content (verified against Microsoft Learn)

### Part 1 of 2: [Developing in Agentic AI Systems Part 1](https://learn.microsoft.com/en-us/training/paths/gh-developing-agentic-systems-1)

| # | Module | Main topics | Exam domain |
|---|---|---|---|
| 1 | [Foundations of Agentic AI in GitHub](https://learn.microsoft.com/en-us/training/modules/foundations-agentic-ai/) | Agent lifecycle (plan, act, evaluate), GitHub as system of record and control plane, anti-patterns, traceability, contributor model | D1 |
| 2 | [Designing Agent Architecture and SDLC Integration](https://learn.microsoft.com/en-us/training/modules/design-agent-architecture-integration/) | Responsibilities per SDLC stage, inputs/outputs/success criteria, separating planning, reasoning and execution, **PR governance (templates, checks, CODEOWNERS, rules, environments)**, workflow outputs and handoffs, observability, tools, MCP, secrets, hooks | D1, D2 |
| 3 | [Tooling, MCP, and Agent Execution Environments](https://learn.microsoft.com/en-us/training/modules/agent-tooling-mcp-execution-environments/) | Agents and GitHub APIs, MCP servers, registries and allow lists, execution context and boundaries (repo, branch, workflow), limits and protections. Exercise: GitHub Agentic Workflows | D2 |

### Part 2 of 2: [Developing in Agentic AI Systems Part 2](https://learn.microsoft.com/en-us/training/paths/github-agentic-systems-part-two/github-agentic-systems-part-two)

| # | Module | Main topics | Exam domain |
|---|---|---|---|
| 4 | [Multi-Agent systems and orchestration](https://learn.microsoft.com/en-us/training/modules/multi-agent-systems-orchestration/) | Multi-agent responsibilities, orchestration with GitHub workflows, isolation (branches, permissions, concurrency), conflict arbitration, attribution and handoffs, failure recovery. Exercise: build an "AI dream team" with Copilot CLI custom agents | D5 |
| 5 | [Memory, State, and Evaluation](https://learn.microsoft.com/en-us/training/modules/memory-state-evaluation/) | Short-term, long-term and external memory, persisting state, context drift, continuity across tools, evaluation signals and quality gates, failure analysis | D3, D4 |
| 6 | [Governance, guardrails, and operations](https://learn.microsoft.com/en-us/training/modules/governance-guardrails-operations/) | Risk-based autonomy, rulesets/checks/CODEOWNERS/environments, human-in-the-loop, least privilege, auditability, operational reliability | D6 |

---

## Exam domains

| Domain | Weight |
|---|---|
| D1 Prepare agent architecture and SDLC processes | 15-20% |
| D2 Implement tool use and environment interaction | 20-25% |
| D3 Manage memory, state, and execution | 10-15% |
| D4 Perform evaluation, error analysis, and tuning | 15-20% |
| D5 Orchestrate multi-agent coordination | 15-20% |
| D6 Implement guardrails and accountability | 10-15% |

---

## Hands-on plan

Status: `[x]` done, `[ ]` to do.

### Step 1: Repo and custom instructions (D1) - done
- [x] Fresh repo pushed to `Rukeshreddy2274/rag_basic`
- [x] `.github/copilot-instructions.md` (repo-wide rules: `uv`, no frameworks, tests mock Ollama, grounding prompt unchanged)
- [x] `.github/pull_request_template.md` (Plan, Evidence and Review checklist sections; matches module 2, "PR governance with templates")

Know for the exam: repo-wide instructions live in `.github/copilot-instructions.md`, path-specific ones in `.github/instructions/*.instructions.md` with `applyTo:`, and agents also read `AGENTS.md`.

### Step 2: Plan, issue, agent PR (D1) - in progress
- [ ] Use Copilot **Plan** mode to plan "offline pytest tests for core RAG functions" before any edit
- [ ] Create GitHub issue #1 "Add offline tests for core RAG behavior" with Goal, Scope and verifiable Acceptance criteria
- [ ] Assign to the coding agent (or run it locally in Agent mode)
- [ ] Review the PR: the PR template's Plan, Evidence and Review checklist must be filled in, and the PR must link the issue (`Closes #1`)

### Step 3: Tools and environment (D2)
- [ ] `.github/workflows/ci.yml`: run `uv sync` and `uv run pytest` on PRs (agent invoked in CI, required check)
- [ ] `.github/workflows/copilot-setup-steps.yml`: install `uv` and dependencies for the coding agent
- [ ] Review the Copilot coding agent firewall settings (environment-level controls)
- [ ] Error handling and retries: add a retry with backoff around the Ollama calls, with tests

### Step 4: MCP (D2)
- [ ] Add the GitHub remote MCP server in VS Code (`.vscode/mcp.json`)
- [ ] Build a small MCP server (Python) that exposes `retrieve()` as a read-only tool
- [ ] Practice MCP registries and allow lists, and per-tool permissions
- [ ] Module 3 exercise: GitHub Agentic Workflows

### Step 5: Memory and state (D3)
- [ ] Save embeddings to disk and invalidate them when the docs or model change (external memory, stale-context prevention)
- [ ] Chat history with a size limit (short-term memory)
- [ ] `docs/progress.md`-style notes so an agent can resume work without repeating steps (durable state)

### Step 6: Evaluation and tuning (D4)
- [ ] Evaluation set: questions plus expected source chunks, report retrieval hit rate
- [ ] Turn on CodeQL, Dependabot and secret scanning as automated evaluation signals
- [ ] Read agent session logs and PRs, classify failures (reasoning, tool misuse, context/environment), then revise instructions

### Step 7: Multi-agent (D5)
- [ ] Custom agents in `.github/agents/` (planner, implementer, tester, reviewer) with handoffs
- [ ] Run two agents in parallel on separate branches, create a conflict on purpose, resolve it
- [ ] Module 4 exercise: AI dream team with Copilot CLI custom agents
- [ ] Practice adding, replacing and retiring an agent while keeping the audit trail

### Step 8: Guardrails (D6)
- [ ] Branch ruleset on `main`: PR required, required checks, no force-push
- [ ] `CODEOWNERS` for `.github/` and `src/rag_basic/rag.py`
- [ ] Environment with required reviewers for any release or deploy step
- [ ] Classify agent actions by risk (read-only, reversible, irreversible) and assign an autonomy level to each
- [ ] Add a similarity threshold so the app answers "I don't know" on weak retrieval

### Step 9: Complete the course and rehearse
- [ ] Finish modules 1-6 on Microsoft Learn (knowledge checks and module assessments)
- [ ] Try the [exam sandbox](https://ghcertdemo.starttest.com/)
- [ ] Re-read the [study guide](https://aka.ms/GH600-StudyGuide), tick off each bullet you can demonstrate in this repo

---

## Self-check: bullets to explain without notes

- Difference between planning, reasoning and execution, and how to block action until a plan is approved
- How to give an agent an inspectable artifact (plan in PR, logs, commit trail)
- Tool permissions, MCP allow lists and registries, repo and branch scope
- Retries, rollbacks and escalation when an agent step fails
- Short-term vs long-term vs external memory, plus expiry and pruning rules
- How to detect and correct context drift and stale context
- Qualitative and quantitative evaluation signals, and how to classify failure root causes
- Orchestration patterns, isolation for parallel agents, conflict arbitration
- Autonomy levels, least privilege, human-in-the-loop only where it reduces risk
