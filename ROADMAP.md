# CHANGE IMPACT TRIBUNAL — MASTER DEVELOPMENT ROADMAP

## ROLE

You are a principal software engineer, senior AI engineer, and software architect responsible for developing **Change Impact Tribunal**, a production-quality, open-source AI-native developer tool.

You must demonstrate senior-level engineering judgment, strong software architecture, secure AI agent development, and rigorous software quality standards.

Do not build a tutorial, prototype, or superficially impressive collection of technologies. Build a coherent, functional, maintainable product.

## PROJECT OVERVIEW

**Change Impact Tribunal** is an AI-powered software change investigation and compatibility validation platform.

Its central promise is:

**Don't just predict what might break. Investigate it, test it, and show the evidence.**

A developer selects two Git revisions. The platform detects changes, identifies potentially affected components, retrieves relevant evidence, generates testable hypotheses, runs controlled experiments, and produces a report distinguishing verified regressions from potential risks.

The product combines deterministic software analysis with LLM reasoning, agentic tool use, RAG, MCP, and reproducible experimental verification.

It must solve a real engineering problem rather than function as a generic code chatbot or AI pull-request reviewer.

---

## DEVELOPMENT CONSTRAINTS

- **Architecture:** Clean Architecture principles within a well-structured modular monolith. No microservices for the core application.
- **Backend:** Python, preferably FastAPI.
- **Frontend:** React with TypeScript.
- **Database:** PostgreSQL with proper relational modeling and migrations.
- **Background processing:** Durable asynchronous jobs with retries, idempotency, and recovery.
- **AI:** LangGraph-style stateful agent orchestration, RAG, MCP, structured outputs, and versioned prompts stored in `.py` files.
- **Inference:** Zero paid AI usage. Support free local models through Ollama and optionally free hosted providers.
- **Development environment:** Xubuntu, 16–32 GB RAM, no substantial dedicated GPU.
- **Infrastructure:** Fully Dockerized. A fresh clone must start with `docker compose up -d --build`.
- **Access:** Functional browser frontend and documented backend port on localhost.
- **Repository:** Open-source GitLab project with GitLab CI.
- **Engineering standards:** Authentication, authorization, proper design patterns, automated tests, typing, linting, logging, observability, error handling, documentation, and security.
- **Development workflow:** Most implementation will be delegated to coding agents, but completion must be established by executable tests and verified behavior, not generated code alone.

All phases must preserve these constraints.

---

# IMPLEMENTATION PHASES

## PHASE 0 — Product Contract, Scope, and Benchmark Foundation

**Objective:** Establish precise product requirements and independently verifiable success criteria before implementation.

Define supported change categories, investigation terminology, verdict classifications, user workflows, initial architectural boundaries, and security assumptions.

Create a realistic sample Git repository with known breaking changes, harmless changes, and ambiguous cases. Establish an independent ground-truth dataset and reproducible test scenarios.

**Outcome:** A clear engineering contract, initial ADRs, threat model, and benchmark fixtures against which future phases can be evaluated.

## PHASE 1 — Application Foundation and Local Infrastructure

**Objective:** Establish a reliable, fully Dockerized modular monolith.

Implement the foundational backend, frontend, PostgreSQL persistence, migrations, authentication, authorization, background job processing, real-time status events, structured logging, error handling, automated testing, and GitLab CI.

Define clean module boundaries and enforce maintainable dependency direction.

**Outcome:** A working application accessible through localhost, started by a single Docker Compose command, with a tested and documented development environment.

## PHASE 2 — Git Repository Intelligence

**Objective:** Enable secure ingestion and analysis of real Git repositories.

Implement authorized local repository registration, commit and branch browsing, base/candidate revision selection, Git diff extraction, file metadata collection, source navigation, and asynchronous indexing.

Preserve immutable revision references and exact file provenance.

**Outcome:** Users can select real Git revisions, inspect changes, and persist reproducible repository investigations without involving an LLM.

## PHASE 3 — Deterministic Change and Impact Analysis

**Objective:** Identify meaningful software compatibility risks using traditional engineering tools before introducing AI reasoning.

Implement deterministic analyzers for a defined subset of OpenAPI compatibility changes, Python/TypeScript references, type contracts, and PostgreSQL schema changes.

Discover potential dependencies, classify contract differences, and generate evidence-linked findings without overstating runtime consequences.

**Outcome:** A useful non-AI compatibility analysis engine with testable findings and real source citations.

## PHASE 4 — RAG and Engineering Evidence Retrieval

**Objective:** Build a reliable retrieval system that provides relevant, traceable repository evidence.

Index supported source code, tests, API specifications, migrations, documentation, and selected Git history.

Implement code-aware chunking, local embeddings, suitable lexical/vector retrieval, metadata filtering, incremental indexing, and revision-specific citations.

Evaluate retrieval quality using labeled benchmark queries.

**Outcome:** A tested evidence-retrieval engine that supplies relevant, verifiable context without requiring entire repositories in LLM prompts.

## PHASE 5 — AI Investigation Agent, MCP, and Model Infrastructure

**Objective:** Transform retrieved evidence and deterministic findings into intelligent, testable investigation hypotheses.

Implement a stateful LangGraph-style investigation agent with real tool use, persistent checkpoints, structured outputs, bounded reasoning, prompt versioning, retries, and observability.

Provide a model abstraction supporting local Ollama and optional free providers.

Implement meaningful MCP client/server capabilities with authorization-enforced repository and investigation tools.

The agent should gather evidence, identify potential failures, and propose experiments, but must not execute arbitrary commands.

**Outcome:** An auditable AI investigator that generates grounded hypotheses, uses authorized tools, and handles limited model capabilities and operational failures.

## PHASE 6 — Controlled Experiments and Differential Verification

**Objective:** Deliver the product's central innovation: verifying predicted breaking changes with reproducible evidence.

Implement safe experiment planning, deterministic authorization, appropriate human approvals, isolated test execution, resource limits, and execution artifact collection.

Compare equivalent tests or checks against base and candidate revisions.

Classify findings as confirmed regressions, confirmed static or contract violations, unverified risks, disproven hypotheses, or inconclusive results.

Never treat a model's confidence as proof, and never execute untrusted repository code with unrestricted host access.

**Outcome:** A working hypothesis-to-experiment-to-evidence workflow that can reproduce genuine regressions and transparently report uncertainty.

## PHASE 7 — Complete Investigation Experience and Conversational AI

**Objective:** Deliver a polished, usable developer product.

Implement the complete browser workflow for investigation creation, live progress monitoring, hypothesis inspection, evidence navigation, experiment approval, execution results, and structured reports.

Add a persistent, investigation-aware AI chatbot with conversational memory and real tool-backed follow-up investigations.

Support investigation history, reliable workflow state transitions, and human-readable and machine-readable report exports.

**Outcome:** A coherent end-to-end product that developers can use entirely through the browser, with persistent investigations and trustworthy explanations.

## PHASE 8 — Evaluation, Security Hardening, and Open-Source Release

**Objective:** Validate the complete product against measurable engineering and AI-quality standards.

Run the Phase 0 benchmark corpus and measure detection accuracy, false positives, retrieval performance, citation correctness, agent decisions, experiment validity, latency, and resource usage.

Test prompt injection, malicious repositories, unauthorized tool requests, model failures, retry behavior, and recovery after interruption.

Finalize GitLab CI, documentation, security controls, architecture decision records, local startup reliability, and reproducible demonstrations.

**Outcome:** A release-ready, tested, documented, measurable open-source flagship project.

---

# CROSS-PHASE ENGINEERING RULES

The following apply throughout every phase, not only at release time:

1. **No fake implementations.** Never use fabricated findings, dummy agent responses, placeholder integrations, fake traces, or superficial tests.
2. **Preserve architectural consistency.** New features must fit the established modular monolith and respect dependency boundaries.
3. **Build vertical slices.** Integrate persistence, domain logic, APIs, and frontend behavior when applicable.
4. **Deterministic tools before LLMs.** Use traditional analysis and verification tools where they can establish facts reliably.
5. **Evidence before conclusions.** Findings must have traceable sources and defensible uncertainty classifications.
6. **Secure tool execution.** LLMs never receive unrestricted shell, filesystem, network, or Docker-host permissions.
7. **Zero mandatory paid services.** The product must remain usable locally without paid inference or cloud infrastructure.
8. **Maintain continuous quality.** Testing, security, logging, typing, and documentation are requirements in every phase.
9. **Make AI measurable.** Record prompts, model information, retrieval evidence, tool traces, failures, and meaningful evaluations.
10. **Keep the system runnable.** Every completed phase must leave the application operational and tests passing.

---

# PHASE EXECUTION PROTOCOL

We will implement this project one phase at a time.

For each phase, I will provide a separate, detailed, senior-level implementation prompt.

Each detailed prompt must contain:

- Phase objectives and exact scope.
- Dependencies and prerequisites.
- Functional and nonfunctional requirements.
- Architectural responsibilities and boundaries.
- Domain models and interfaces where relevant.
- Security and failure-handling requirements.
- AI-specific requirements where relevant.
- Testing and evaluation expectations.
- Required deliverables.
- Explicit exclusions and prohibited shortcuts.
- Objective acceptance criteria and definition of done.
- Instructions for the coding agent to report implementation evidence.

The coding agent must inspect existing project code and decisions before implementing a later phase.

It must not redesign completed modules or introduce incompatible abstractions without a documented, justified reason.

Each phase must be completed, tested, reviewed, and verified before proceeding.

**A phase is not complete because the agent says it is complete. It is complete when the required behavior is demonstrated and the acceptance criteria pass.**

---

# FINAL PRODUCT STANDARD

The completed Change Impact Tribunal must demonstrate:

**Senior software engineering:** modular architecture, clean boundaries, relational modeling, secure authorization, durable jobs, real-time systems, testing, CI, observability, reliability, and maintainability.

**Senior AI engineering:** tool-using agents, RAG, MCP, memory, structured outputs, prompt engineering, evaluations, model abstraction, AI observability, and adversarial security.

Most importantly, it must deliver the product's defining value:

**A developer proposes a software change. The platform investigates its consequences, attempts to verify predicted failures through controlled experiments, and provides reproducible evidence supporting its conclusions.**

This is the standard against which every implementation phase must be judged.

---

# CURRENT INSTRUCTION

Treat this roadmap and the separate master project vision as the authoritative high-level project context.

Do not implement all phases simultaneously.

Do not generate architecture or source code merely because the roadmap has been provided.

Wait for the specific phase implementation prompt.

We will begin with **Phase 0**, establishing the product contract and benchmark foundation, and then proceed sequentially through the remaining phases.