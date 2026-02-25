---
status: complete
phase: 01-foundation
source: 01-01-SUMMARY.md, 01-02-SUMMARY.md, 01-03-SUMMARY.md
started: 2026-02-25T22:00:00Z
updated: 2026-02-25T23:23:00Z
---

## Current Test

[testing complete]

## Tests

### 1. Pipe App Type in Sidebar Menu
expected: In the Baserow UI, clicking the "+" or "Create new" button in the sidebar should show "Pipe" as one of the available application types (alongside Database, Dashboard, etc.). The icon should be a fork/branch icon (iconoir-git-fork).
result: pass

### 2. Create a Pipe Application
expected: Selecting "Pipe" from the create menu should successfully create a new Pipe application. It should appear in the sidebar with the fork icon and default name. No errors or blank screens.
result: pass

### 3. Pipe App Registered in Backend
expected: Running PipeApplicationType import in the backend container should succeed without errors.
result: pass

### 4. All 5 Field Types Registered in Backend
expected: Importing CurrencyFieldType, AssigneeSelectFieldType, CPFFieldType, CNPJFieldType, ConnectorFieldType in the backend container should succeed — all 5 pipe field types import successfully.
result: pass

### 5. Database Migrations Apply Successfully
expected: All 3 pipe migrations (0001_initial, 0002_currency_and_assignee_fields, 0003_cpf_cnpj_connector_fields) should be applied.
result: pass

### 6. CPF Validation Logic
expected: _validate_cpf("52998224725") returns True (valid CPF), _validate_cpf("00000000000") returns False (all same digits rejected), _validate_cpf("12345678901") returns False (bad checksum), _validate_cpf("529.982.247-25") returns True (strips formatting).
result: pass

### 7. CNPJ Validation Logic
expected: _validate_cnpj("11222333000181") returns True (valid CNPJ), _validate_cnpj("00000000000000") returns False (all same digits), _validate_cnpj("12345678901234") returns False (bad checksum).
result: pass

## Summary

total: 7
passed: 7
issues: 0
pending: 0
skipped: 0

## Gaps

[none]
