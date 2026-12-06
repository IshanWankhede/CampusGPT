# Authorization & Scoping Policies (`app/policies`)

Centralized policy helpers implement **PD-07 (Multi-College Isolation)**, **PD-14 (Scoped Designations)**, and **Doc 12 (Role & Permission Matrix)**.

## Core Rules

1. **Deny by default:** Every non-public endpoint and AI/Vapi tool must authorize through `app.policies` before returning or mutating data.
2. **Institution scoping (PD-07):** Use `require_institution_scope` on queries and `assert_institution_access(db, user, entity.institution_id)` on resource lookups so users never leak or modify data across institutions.
3. **Role boundaries:**
   - Primary roles remain `ADMIN`, `FACULTY`, `STUDENT`.
   - Students with a pending `FACULTY` `RoleRequest` have `user.role == UserRole.STUDENT` until approved — `is_approved_faculty(user)` returns `False` and faculty APIs return `403`.
4. **Scoped designations (PD-14):** Use `has_designation(db, user, "HOD", department_id=...)` or `require_designation("PLACEMENT_COORDINATOR")` rather than introducing new roles.
5. **Enrolment & Assignment checks:** Use `is_student_enrolled_in_class` and `is_faculty_assigned` for course, attendance, timetable, and assignment scoping.

## Adding Policies for a New Module

1. Add domain-specific predicates (e.g. `can_view_submission`, `can_publish_notice`) inside `app/policies/<module>.py` and re-export them from `app/policies/__init__.py`.
2. Reuse `assert_institution_access`, `has_designation`, `is_student_enrolled_in_class`, and `is_faculty_assigned`.
3. Add positive and negative (cross-institution, wrong-role, pending-faculty) tests in `backend/tests/`.
