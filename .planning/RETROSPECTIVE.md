# Project Retrospective

*A living document updated after each milestone. Lessons feed forward into future planning.*

## Milestone: v1.0 — Core Workflow Engine

**Shipped:** 2026-02-27
**Phases:** 12 | **Plans:** 29 | **Timeline:** 3 days

### What Was Built
- Complete Pipefy-style workflow engine as a new Baserow application type
- Kanban board with drag-drop, SLA badges, real-time WebSocket updates
- SLA governance with business-hours calculation, Brazilian holidays, DST handling
- Phase rules with required-field enforcement and conditional visibility
- Automation triggers for phase transitions and SLA breaches
- Start Form with public guest access for external card submission
- Admin configuration UI for WorkCalendar, SLA, StartForm, and PhaseRules
- 5 new field types: currency, CPF, CNPJ, assignee_select, connector

### What Worked
- Non-negotiable build order (field types → models → SLA/rules → automations → Start Form → Kanban) prevented integration surprises
- Type/Registry/Handler/Service pattern consistency across all 12 phases — followed Baserow conventions throughout
- Gap closure phases (8-12) identified by milestone audit were efficient — small, focused fixes rather than large rework
- Manual migration numbering (bypassing makemigrations) avoided premium/enterprise module dependency issues
- Immutable CardPhaseHistory and select_for_update from day one — no retroactive data integrity fixes needed

### What Was Inefficient
- Phase 01 missing VERIFICATION.md — had to rely on integration checker for 10 requirements
- SUMMARY.md files lack `requirements-completed` frontmatter — documentation tooling gap persisted across all phases
- Phase 03 VERIFICATION.md never updated after lifecycle gaps were closed by Phase 8/10
- Phase 04 ROADMAP.md status line showed "1/2 In Progress" even after completion — manual status updates are error-prone
- Phase 09 Plan 01 took 89 minutes (vs 2-13 min for other plans) — rule modal debugging was disproportionately expensive

### Patterns Established
- PositiveIntegerField (not FK) for cross-references to avoid cascade complexity
- Local imports inside methods to prevent circular imports in signal handlers
- pipe_id as WebSocket group key — all phase/card events for a pipe broadcast to same group
- `identify-then-dispatch` pattern for SLA sweep — collect breached cards before bulk update
- `transaction.atomic()` with `select_for_update` for once-only automation firing

### Key Lessons
1. Build order matters more than parallel execution — sequential phases with clear dependencies prevented integration debt
2. Gap closure phases are cheaper than getting it right the first time at scale — 5 small fix phases (8-12) were more efficient than one large "polish" phase
3. Manual migration numbering is a project convention, not a workaround — document it early
4. VERIFICATION.md should be written during phase execution, not deferred — Phase 01's missing verification caused audit noise

### Cost Observations
- Model mix: 100% opus (all phases executed by opus agents)
- Sessions: ~10-12 sessions across 3 days
- Notable: 29 plans averaged ~7.9 min each for phases 1-4; later phases were faster due to established patterns

---

## Cross-Milestone Trends

### Process Evolution

| Milestone | Timeline | Phases | Key Change |
|-----------|----------|--------|------------|
| v1.0 | 3 days | 12 | Initial milestone — established all patterns |

### Cumulative Quality

| Milestone | Requirements | Coverage | Gap Closure Phases |
|-----------|-------------|----------|-------------------|
| v1.0 | 47/47 | 100% | 5 (phases 8-12) |

### Top Lessons (Verified Across Milestones)

1. Non-negotiable build order prevents integration debt
2. Gap closure phases are efficient — small focused fixes over large rework
