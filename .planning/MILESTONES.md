# Milestones

## v1.0 Core Workflow Engine (Shipped: 2026-02-27)

**Phases completed:** 12 phases, 29 plans
**Timeline:** 3 days (2026-02-25 → 2026-02-27)
**Codebase:** 17,510 LOC (7,882 Python + 9,628 Vue/JS), 498 files modified
**Requirements:** 47/47 satisfied

**Key accomplishments:**
1. Pipe application type with 5 new field types (currency, CPF, CNPJ, assignee, connector)
2. Card lifecycle with phases, sequential numbering, audit trail, and threaded comments
3. SLA governance with business-hours calculation, Brazilian holidays, and DST-safe arithmetic
4. Phase rules with required-field enforcement and conditional visibility
5. Automation triggers for phase transitions and SLA breaches with recursion protection
6. Start Form with public guest access for external card submission
7. Full Kanban board with drag-drop, SLA badges, real-time WebSocket updates, and admin config UI

**Tech debt (from audit):**
- Phase 01 missing VERIFICATION.md (10 requirements confirmed working by integration checker)
- Phase 03 VERIFICATION.md not updated after Phase 8/10 fixes
- No SUMMARY.md frontmatter across phases
- `_SLA_INDICATOR_COLORS` missing `approaching` key (no consumer)

**Archives:**
- `.planning/milestones/v1.0-ROADMAP.md`
- `.planning/milestones/v1.0-REQUIREMENTS.md`
- `.planning/milestones/v1.0-MILESTONE-AUDIT.md`
