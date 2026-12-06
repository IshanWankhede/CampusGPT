# 08 — Database Architecture

> **Provenance — read before trusting any "existing repository" statement.** Statements about the existing CampusGPT repository come from a read-only audit of an **older snapshot** (`CampusGPT-main.zip`) made earlier in this project. That snapshot is **not** the current live repository, nothing was executed, and no database was touched. All such statements are labelled **PO-RV — Previously observed, re-verification required**. The codebase is the source of truth for what exists; this documentation defines the intended architecture and requirements. Where they disagree, document the discrepancy and request review. Every prompt requires Antigravity to inspect the actual repository before acting; file paths in this package are previously observed paths, not guaranteed ones.

## 1. Principles
PostgreSQL only. SQLAlchemy 2.x models; Alembic **additive** migrations; UUID primary keys (as the existing tables use — REQUIRES VERIFICATION of the exact type); timestamps with time zone; foreign keys enforced; soft delete only where retention requires it. No second user table: every person is a row in `users`, with profile tables referencing it.

## 2. Existing schema (audit-reported)
| Object | Status |
|---|---|
| `users` | IMPLEMENTED (PO-RV) |
| `otp_verifications` | IMPLEMENTED (WP2: `verified_at` added via 0007) |
| `alembic_version` | Head: `0008` (test db migrated to 0008; live dev db preserved at 0005) |
| PostgreSQL enums: user role, college, auth provider, OTP purpose, role request status | IMPLEMENTED |
| pgvector extension | IMPLEMENTED via additive migration 0006 |

## 3. Proposed foundation additions (Stage 0)
| Object | Work package | Shape |
|---|---|---|
| `role_requests` | WP2 | id, user_id FK users, requested_role, status[PENDING|APPROVED|REJECTED], reviewed_by FK users, reviewed_at, note, created_at |
| `login_codes` | WP4 | id, code_hash UNIQUE, user_id FK users, expires_at, used_at, created_at |
| `refresh_tokens` | WP6 | id, jti UNIQUE, family_id, user_id FK users, issued_at, expires_at, revoked_at, replaced_by, user_agent, ip_hash |
| `auth_attempts` | WP5 | id, action, identifier_hash, ip_hash, success, created_at; index (action, identifier_hash, created_at) |
| `audit_logs` | WP11 | id, actor_id, action, target_type, target_id, outcome, ip_hash, request_id, metadata JSON, created_at (append-only) |
| `otp_verifications.verified_at` | WP2 | nullable timestamptz; set only on successful verification |

## 4. Academic structure (Stage 1 — IMPLEMENTED in P05, rev `0013`)
| Object | Decision / phase | Shape |
|---|---|---|
| `institutions` | PD-07 (Option B) | id, code UNIQUE (`COEP`/`PICT`/`VIT`), name, is_active, created_at, updated_at; `users.institution_id` nullable FK backfilled from `users.college` |
| `departments` / `programs` / `branches` | P05 | id, institution_id FK, code, name, parent FKs (`department_id`, `program_id`) |
| `academic_years` / `semesters` | P05 | id, institution_id FK, label/number, starts_on, ends_on, is_current |
| `subjects` / `classes` | P05 | id, institution_id FK, branch_id, academic_year_id (on classes), semester_id, code/name, credits/section |
| `student_profiles` / `faculty_profiles` | P05 | id, user_id UNIQUE FK, institution_id FK, department_id, roll_no/prn or employee_code/title |
| `enrolments` / `faculty_assignments` | P05 | id, institution_id FK, student_id/faculty_id, class_id, semester_id, subject_id (on faculty_assignments) |
| `designations` / `user_designations` | PD-14 | scoped `HOD`/`DEAN`/`CLASS_COORDINATOR`/`PLACEMENT_COORDINATOR`/`OPPORTUNITIES_COORDINATOR` with institution/department/class scope and `revoked_at` |

## 5. Proposed module tables
Listed per module in docs 13–27 and consolidated in doc 09.

## 6. ER overview (PROPOSED, simplified)
```mermaid
erDiagram
    USERS ||--o| STUDENT_PROFILES : has
    USERS ||--o| FACULTY_PROFILES : has
    USERS ||--o{ ROLE_REQUESTS : requests
    USERS ||--o{ REFRESH_TOKENS : owns
    CLASSES ||--o{ ENROLMENTS : contains
    STUDENT_PROFILES ||--o{ ENROLMENTS : joins
    SUBJECTS ||--o{ TIMETABLE_ENTRIES : scheduled
    TIMETABLE_ENTRIES ||--o{ ATTENDANCE_SESSIONS : opens
    ATTENDANCE_SESSIONS ||--o{ ATTENDANCE_RECORDS : has
    ASSIGNMENTS ||--o{ SUBMISSIONS : receives
    DOCUMENTS ||--o{ DOCUMENT_VERSIONS : versions
    DOCUMENT_VERSIONS ||--o{ DOCUMENT_CHUNKS : indexed_as
    CONVERSATIONS ||--o{ MESSAGES : contains
    STUDENT_PROFILES ||--o{ FACE_CONSENTS : grants
    STUDENT_PROFILES ||--o| FACE_TEMPLATES : enrolled_as
    ATTENDANCE_SESSIONS ||--o{ VERIFICATION_EVENTS : verifies
    ATTENDANCE_RECORDS ||--o{ ATTENDANCE_OVERRIDES : overridden_by
    USERS ||--o{ VOICE_SESSIONS : starts
```
Full diagram: `docs/architecture/diagrams/04_database_er.md`.

## 7. Migration policy
See `docs/foundation-stabilisation/Database_Backup_and_Migration_Safety.md`. Summary: additive only, hand-reviewed, backed up, single head, forward-only in production, never edit existing revisions.

## 8. Vector storage (PROPOSED, P14)
`document_chunks.embedding vector(N)` plus a `tsvector` column for hybrid search; dimension fixed by PD-11; permission metadata on the chunk row or joined from the document ACL.

## 9. Data retention
Conversations: user-deletable. Biometrics: deleted on withdrawal. Audit logs: retained per institutional policy (to be set). Documents: per retention rule in doc 18.
