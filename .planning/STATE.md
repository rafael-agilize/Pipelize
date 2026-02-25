## Current Position

Phase: Not started (defining requirements)
Plan: —
Status: Defining requirements
Last activity: 2026-02-25 — Milestone v1.0 started

## Project Reference

See: .planning/PROJECT.md (updated 2026-02-25)

**Core value:** Users can create visual workflow pipelines where Cards flow through sequential Phases with enforced rules, SLAs, and automated actions.
**Current focus:** Milestone v1.0 — Core Workflow Engine

## Accumulated Context

- Baserow is a mature, production-grade platform with 28 field types, 6 views, 4 app types
- Plugin architecture uses Type + Registry + Handler + Service patterns
- New Pipe app type will be registered alongside database, builder, automation, dashboard
- REST API only for v1.0 (no GraphQL)
- Must reuse existing field system and not break existing features
