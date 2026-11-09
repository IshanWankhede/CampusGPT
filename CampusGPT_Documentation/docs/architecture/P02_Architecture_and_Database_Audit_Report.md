# P02 Architecture and Database Audit Report

**Audit Phase:** P02 — Architecture and Database Audit  
**Execution Context:** Strictly Read-Only Repository & Database State Inspection  
**Date:** 2026-11-09  
**Status:** Complete  

---

## 1. Executive Summary

Following the completion of Stage 0 foundation stabilisation (WP0–WP11) and the Step 17 regression verification, this report provides a verified architectural baseline of the live CampusGPT repository. It documents the exact state of all database models, Alembic migrations, HTTP/WebSocket endpoints, settings, dependencies, college domain mechanisms, and provides the architectural solutions for **PD-07** (Multi-College Isolation) and **PD-14** (Designation & Permission Model) required prior to Phase P05 and academic table creation.

---

## 2. Verified Database Inventory

### 2.1 Applied Migration Chain (`backend/alembic/versions/`)
The migration history forms an unbroken, strictly linear DAG from `0001` to `0012` with exactly one head (`0012`) and zero branch points:

| Revision | Down Revision | Description | Schema Impact |
|---|---|---|---|
| `0001_create_users` | `None` | Initial user table creation | Creates `users` table and `user_role` enum (`ADMIN`, `FACULTY`, `STUDENT`) |
| `0002_add_email_verification` | `0001` | OTP email verification | Creates `otp_verifications` table & `otp_purpose` enum |
| `0003_allow_pending_email_otps` | `0002` | Nullable user_id for OTP | Alters `otp_verifications.user_id` to nullable |
| `0004_add_college_and_auth_provider` | `0003` | Multi-college & auth provider | Adds `college` (`college_name` enum) and `auth_provider` enum |
| `0005_alter_profile_picture_to_text` | `0004` | Profile picture length | Alters `users.profile_picture` to `TEXT` |
| `0006_enable_pgvector_extension` | `0005` | Vector database foundation | Enables `CREATE EXTENSION IF NOT EXISTS vector` |
| `0007_add_verified_at_to_otp_verifications` | `0006` | C2 OTP lockout remediation | Adds `verified_at TIMESTAMP WITH TIME ZONE` |
| `0008_create_role_requests_table` | `0007` | C3 Faculty approval lifecycle | Creates `role_requests` table & `role_request_status` enum |
| `0009_create_login_codes_table` | `0008` | WP4 OAuth security | Creates `login_codes` table for one-time browser-bound exchange |
| `0010_create_auth_attempts_table` | `0009` | WP5 Rate limiting | Creates `auth_attempts` table (dual-dimension throttling) |
| `0011_create_refresh_tokens_table` | `0010` | WP6 Token rotation & revocation | Creates `refresh_tokens` table (family tracking, leeway window) |
| `0012_create_audit_logs_table` | `0011` | WP11 Persistent audit trail | Creates `audit_logs` table (JSONB metadata, nullable actor) |

### 2.2 SQLAlchemy Models (`backend/app/models/`)
All models inherit from `Base` (`backend/app/models/user.py`), are registered in `Base.metadata`, and pass `alembic check` with 0 drift:

1. **`User` (`users` table)**
   - `id`: `CHAR(32)` (UUID hex primary key)
   - `email`: `VARCHAR(255)` (unique, indexed)
   - `hashed_password`: `VARCHAR(255)` (nullable for OAuth-only users)
   - `full_name`: `VARCHAR(255)`
   - `role`: Enum `UserRole` (`ADMIN`, `FACULTY`, `STUDENT`)
   - `college`: Enum `CollegeName` (`COEP`, `PICT`, `VIT`) (nullable for system admins)
   - `auth_provider`: Enum `AuthProvider` (`LOCAL`, `GOOGLE`)
   - `google_id`: `VARCHAR(255)` (nullable, unique, indexed)
   - `profile_picture`: `TEXT` (nullable)
   - `is_active`: `BOOLEAN` (default `True`)
   - `is_email_verified`: `BOOLEAN` (default `False`)
   - `created_at`, `updated_at`: `DATETIME`

2. **`OtpVerification` (`otp_verifications` table)**
   - `id`: `CHAR(32)` PK
   - `user_id`: `CHAR(32)` (nullable FK to users)
   - `email`: `VARCHAR(255)` (indexed)
   - `otp_hash`: `VARCHAR(255)` (bcrypt hashed OTP)
   - `purpose`: Enum `OtpPurpose` (`EMAIL_VERIFY`, `PASSWORD_RESET`)
   - `expires_at`: `DATETIME`
   - `attempts`: `INTEGER` (lockout threshold at 5)
   - `is_used`: `BOOLEAN`
   - `verified_at`: `DATETIME` (nullable)
   - `created_at`: `DATETIME`

3. **`RoleRequest` (`role_requests` table)**
   - `id`: `CHAR(32)` PK
   - `user_id`: `CHAR(32)` (FK to users)
   - `applicant_email`: `VARCHAR(255)` (indexed)
   - `requested_role`: Enum `UserRole`
   - `status`: Enum `RoleRequestStatus` (`PENDING`, `APPROVED`, `REJECTED`)
   - `reviewed_by`: `CHAR(32)` (FK to users)
   - `reviewed_at`: `DATETIME`
   - `note`: `TEXT`
   - `created_at`: `DATETIME`

4. **`LoginCode` (`login_codes` table)**
   - `id`: `CHAR(32)` PK
   - `user_id`: `CHAR(32)` (FK to users)
   - `code_hash`: `VARCHAR(64)` (SHA-256)
   - `nonce_hash`: `VARCHAR(64)` (SHA-256)
   - `expires_at`: `DATETIME` (60s lifetime)
   - `used_at`: `DATETIME` (atomic single-use exchange)
   - `created_at`: `DATETIME`

5. **`AuthAttempt` (`auth_attempts` table)**
   - `id`: `UUID` PK
   - `action`: `VARCHAR(32)` (`login`, `otp_send`, `otp_verify`, `password_reset`)
   - `identifier_hash`: `VARCHAR(64)` (SHA-256 of email/identifier)
   - `ip_hash`: `VARCHAR(64)` (salted SHA-256 of client IP)
   - `success`: `BOOLEAN`
   - `created_at`: `DATETIME`

6. **`RefreshToken` (`refresh_tokens` table)**
   - `id`: `UUID` PK
   - `jti`: `UUID` (unique token ID)
   - `family_id`: `UUID` (family scope)
   - `user_id`: `UUID` (FK to users)
   - `issued_at`: `DATETIME`
   - `expires_at`: `DATETIME`
   - `revoked_at`: `DATETIME`
   - `replaced_by`: `UUID`
   - `user_agent`: `VARCHAR(256)`
   - `ip_hash`: `VARCHAR(64)`
   - `created_at`: `DATETIME`

7. **`AuditLog` (`audit_logs` table)**
   - `id`: `UUID` PK
   - `actor_id`: `UUID` (nullable FK to users with `ON DELETE SET NULL`)
   - `action`: `VARCHAR(64)`
   - `target_type`: `VARCHAR(64)`
   - `target_id`: `UUID`
   - `outcome`: `VARCHAR(32)`
   - `ip_hash`: `VARCHAR(64)`
   - `request_id`: `VARCHAR(64)`
   - `metadata`: `JSONB` (PostgreSQL) / `JSON` fallback
   - `created_at`: `DATETIME`

---

## 3. Verified API Endpoint Inventory

All endpoints are registered under `/api/v1` or system health:

### System & Health Endpoints
- `GET /health` — Sanitized health check, returns `{"status": "ok"}`
- `GET /docs`, `/redoc`, `/openapi.json` — Exposed in `ENV=development` only; 404 in staging/production

### Authentication Endpoints (`/api/v1/auth`)
- `POST /api/v1/auth/register` — Local registration (domain validated; faculty creates student + role_request)
- `POST /api/v1/auth/login` — Password authentication (timing equalized; rate limited)
- `GET  /api/v1/auth/google/login` — Initiates OAuth with college selection & binding cookie
- `GET  /api/v1/auth/google/callback` — Validates Google callback, verifies binding cookie, issues one-time login code
- `POST /api/v1/auth/google/exchange` — Exchanges one-time code + binding cookie for JWT tokens
- `POST /api/v1/auth/refresh` — Rotates refresh token with 10s leeway window for tab races
- `POST /api/v1/auth/logout` — Revokes current token family
- `POST /api/v1/auth/logout-all` — Revokes all active refresh tokens for the authenticated user
- `GET  /api/v1/auth/me` — Returns current authenticated user profile
- `POST /api/v1/auth/send-otp` — Sends institutional email OTP (rate limited; user enumeration protected)
- `POST /api/v1/auth/verify-otp` — Verifies OTP with 5-guess lockout window
- `POST /api/v1/auth/forgot-password` — Password reset request (user enumeration protected)
- `POST /api/v1/auth/reset-password` — Password reset execution with verified OTP

### Administrative Endpoints (`/api/v1/admin`)
- `GET  /api/v1/admin/role-requests` — Lists role requests (admin only)
- `POST /api/v1/admin/role-requests/{request_id}/approve` — Approves faculty role promotion
- `POST /api/v1/admin/role-requests/{request_id}/reject` — Rejects faculty role promotion

---

## 4. Current Multi-College & Institutional Domain Architecture

### Existing Code Analysis:
1. **Model:** `User.college` stores a PostgreSQL native enum `college_name` (`COEP`, `PICT`, `VIT`).
2. **Domain Mapping (`backend/app/auth/service.py`):**
   - `COEP` -> `coep.ac.in` (also accepts `coep.edu`, `coep.edu.in`)
   - `PICT` -> `pict.edu`
   - `VIT` -> `vit.edu`
3. **Enforcement:**
   - On registration and OTP dispatch, `validate_college_email_domain` and `derive_college_from_email` ensure that the email domain strictly matches the selected college.
   - On Google OAuth, the user's Google-verified email domain is verified against the pre-selected college parameter stored in the cryptographic state token.

---

## 5. Architectural Resolutions for Stage 1 Prerequisites

### 5.1 Resolution for PD-07: Multi-College Data Isolation

**Context:** The existing implementation attaches `college` directly to `users`. However, academic tables (attendance, courses, timetables, assignments) do not yet exist. If academic entities lack an institution identifier, querying across institutions requires joins through `users` or risks data leakage.

**Recommendation (Option B — Additive Institution Scope):**
- Preserve `users.college` as the primary user institution affiliation.
- In all forthcoming academic entities created in Stage 2 (courses, batches, departments, attendance sessions, notices), include an explicit `college: CollegeName` column with an index.
- FastAPI dependency injection will provide an `InstitutionalScope` dependency:
  ```python
  def require_institution(current_user: Annotated[User, Depends(get_current_user)]) -> CollegeName:
      if not current_user.college:
          raise HTTPException(400, "User has no assigned college institution")
      return current_user.college
  ```
- **Benefit:** Guarantees strong tenant isolation at the query level (`WHERE college = :college`) without requiring a heavyweight multi-database rewrite, fully preserving existing authentication code.

### 5.2 Resolution for PD-14: Designation & Permission Model

**Context:** Academic departments require specialized roles (e.g., Head of Department, Dean, Class Coordinator, Lab In-charge) without creating new top-level database enum roles.

**Recommendation:**
- Keep primary `UserRole` as `ADMIN`, `FACULTY`, and `STUDENT`.
- In Phase P05/P06, introduce a lightweight `user_designations` table:
  - `id`: `UUID`
  - `user_id`: `UUID` (FK `users.id`)
  - `designation`: `VARCHAR(64)` (`HOD`, `DEAN`, `COORDINATOR`, `MENTOR`)
  - `department`: `VARCHAR(64)` (`COMPUTER_SCIENCE`, `MECHANICAL`, etc.)
  - `scope_id`: `VARCHAR(64)` (optional batch or section identifier)
  - `granted_at`: `DATETIME`
- FastAPI role dependencies will inspect both primary role and active designations (e.g. `require_designation("HOD", department="...")`).

---

## 6. Gap Analysis for Academic ERP Tables (Stage 2)

The current schema contains **only authentication and security tables**. The following academic subsystems are completely absent from the database and must be created additively in Stage 2:

| Phase | Subsystem | Tables to Create |
|---|---|---|
| **P06** | Student Profile & Records | `student_profiles`, `departments`, `programs` |
| **P08** | Timetable & Scheduling | `courses`, `course_offerings`, `timetable_slots`, `classrooms` |
| **P07** | Attendance & Biometrics | `attendance_sessions`, `attendance_records`, `biometric_templates` (PD-10) |
| **P09** | Assignments & Submissions | `assignments`, `assignment_submissions`, `assignment_grades` |
| **P10** | Notices & Notifications | `notices`, `notice_reads`, `notifications` |
| **P11** | Document Management | `documents`, `document_chunks` (vector embeddings) |

---

## 7. Audit Sign-off

- [x] All 7 existing models, 12 migrations, and 17 API endpoints inventoried from live code.
- [x] Zero drift on live schema verified.
- [x] PD-07 and PD-14 recommendations documented.
- [x] No application or migration files modified during this audit.
