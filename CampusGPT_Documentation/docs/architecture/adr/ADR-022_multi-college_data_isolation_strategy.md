# ADR-022 — Multi-college data isolation strategy

- **Status:** APPROVED (PD-07 — Option B, 2026-12-06)
- **Implementation status:** Implemented in P05 (migration 0013 + `app/policies`)

## Context
Multi-college login (`COEP`, `PICT`, `VIT`) exists on `users.college`; academic modules require strict multi-tenant data boundaries.

## Decision
Introduce a canonical `institutions` table (`id`, `code`, `name`, `is_active`) and enforce `institution_id` foreign-key scoping across all academic structure and module tables, with nullable additive `users.institution_id` backfilled from `users.college`. Global administrators (`institution_id IS NULL`) manage across institutions; scoped users and admins are restricted to their resolved `institution_id` via `app.policies.core.assert_institution_access`.

## Alternatives considered
- Attribute-only (`users.college` string/enum only)
- Drop multi-college support

## Consequences
Every academic table created in Stage 1–2 carries an indexed `institution_id` FK and enforces tenant boundaries at the policy/service layer.

## Security implications
Cross-institution reads or writes fail closed with HTTP 403 Forbidden in `app/policies`.
