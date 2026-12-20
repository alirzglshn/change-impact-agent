# Product contract

Change Impact Tribunal investigates the consequences of a proposed software change. A report traces
each conclusion to the Git revision, source location, and observation that support it. The project
vision and phase order are in [the master prompt](../AGENTS.md) and [the roadmap](../ROADMAP.md).

## Developer workflow

A developer signs in and registers a repository within an authorized local workspace. They choose a
base revision, a candidate revision, and compatibility categories. They follow a live investigation,
inspect relevant source and evidence, and review permission requests for experiments. The report
cites the observations that support each finding. The developer can revisit results and ask
follow-up questions within the investigation.

Phase 1 delivers registration, sign-in, and a private job workspace. A checksum job exercises the
same persistence and event infrastructure that investigations will use. Repository registration
begins in Phase 2.

## Supported scope for the initial investigation engine

| Category | Initial support |
| --- | --- |
| API compatibility | OpenAPI response fields, requiredness, primitive types, enum changes, response codes and internal Python/TypeScript consumers where evidence exists |
| PostgreSQL compatibility | Column additions, renames or removals, constraint changes, and their relationships to SQL queries, migrations, and supported Python models |
| Code and type contracts | Python function signatures and TypeScript types or exported contracts with identifiable consumers |

Cross-repository discovery, arbitrary languages, authorization semantics, background-event contracts,
configuration compatibility, and general business-rule reasoning are outside the initial engine
scope. External consumers with unavailable source can still be represented as an evidence gap.
There is no guarantee of exhaustive impact discovery.

## Lifecycle and terminology

1. Pin **base** and **candidate** to immutable Git commit IDs. A branch name is an input selector.
2. Detect **changes** and identify **dependencies** that reference relevant contracts or behavior.
3. Record **evidence** as a revision, file path, and line range or an immutable execution observation.
4. Form a **hypothesis** with a testable failure condition and scope. A dependency alone does not establish failure.
5. Propose an **experiment** with an allowed check, inputs, scope, budget, and expected observation.
6. Authorize permitted checks, then record equivalent base and candidate results where applicable.
7. Classify each **finding** and retain it in a report with citations, limitations, and reproducibility information.

The product will distinguish pending approval, active execution, completion, failure, cancellation,
and inconclusive evidence. Execution failure and investigated software failure have independent
representations. Phase 1 jobs have only queued, running, succeeded, and failed states.

## Finding classifications

| Classification | Evidence required |
| --- | --- |
| Confirmed runtime or test regression | A check on equivalent inputs and comparable environments passes on base and fails on candidate, with the candidate failure tied to the change. Link the check, outputs, revisions, and relevant source. |
| Confirmed static or contract violation | A deterministic analyzer, compiler, or contract comparison establishes a specific violated rule or incompatible interface. Cite both sides and the check. Runtime consequences require independent runtime evidence. |
| Potential unverified impact | A plausible dependency and failure mechanism have traceable evidence. Identify the missing confirmation and the affected scope. |
| Disproven hypothesis | A valid observation contradicts the stated prediction under the checked conditions. Keep the original hypothesis, conditions, and counterevidence. |
| Inconclusive result | A specific hypothesis remains undecidable because of unreliable, incomplete, or contradictory observations. Document the reason and any checks attempted. |

Failure on both revisions describes a baseline problem or an inconclusive differential result. A
passing check supports only the conditions it exercised. For example, removing a published partner
field can prove a contract incompatibility while the impact on deployed partner software remains
unverified.

## Product requirements

- Each operation has an actor, resource scope, and authorization decision. Evidence access follows the repository and investigation scope.
- Reports and experiments refer to immutable revisions and must be reproducible from saved inputs, methodology, and observable outputs where artifacts are available.
- Investigation and indexing work is durable, bounded, observable, and retryable. Real progress comes from persisted events.
- The local deployment supports 16–32 GB RAM, no dedicated GPU, and zero required paid services. Optional future model adapters must preserve the local path.
- Tools and models have explicit budgets and independently enforced permissions. Model output remains input to validation and authorization.
- Logs correlate failures and executions while excluding credentials, tokens, and sensitive repository data.

## Phase dependencies and acceptance

| Phase | Dependency and observable result |
| --- | --- |
| 0 | Contract, threat model, ADRs, and at least 12 reproducible scenarios with independent oracles |
| 1 | Compose startup, migrated PostgreSQL, browser auth, private durable jobs, persisted SSE, and automated checks |
| 2 | Phase 1 identity, persistence and queue. Pin revisions and ingest authorized repositories with provenance. |
| 3 | Phase 2 Git metadata and Phase 0 expected behavior. Produce evidence-linked deterministic findings. |
| 4 | Phase 2 provenance. Measure retrieval quality against labeled evidence. |
| 5 | Phases 3–4 findings and retrieval. Produce bounded, auditable hypotheses and enforce tool authorization. |
| 6 | Phase 5 hypotheses and Phase 1 durable state. Execute approved compatibility checks in isolation. |
| 7 | Phases 2–6. Expose investigation, approval, reports, and scoped follow-up in the browser. |
| 8 | End-to-end workflow. Run reproducible evaluations, record limits, and complete release hardening. |

Each phase requires a passing verification run with reported commands and outputs. See the
[verification guide](../README.md) for executable checks and [project status](PROJECT_STATUS.md) for
the evidence recorded for this checkout.
