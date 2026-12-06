"""Centralized authorization and scoping policies (P05, PD-07, PD-14).

All ERP modules and AI tools must import authorization checks from this package
rather than re-implementing role, institution, designation, or enrolment checks.
"""

from collections.abc import Callable
from typing import Annotated
import uuid

from fastapi import Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.database.session import get_db
from app.models.academic import (
    AcademicClass,
    Enrolment,
    FacultyAssignment,
    FacultyProfile,
    Institution,
    StudentProfile,
)
from app.models.designation import Designation, UserDesignation
from app.models.user import User, UserRole


def resolve_user_institution_id(db: Session, user: User) -> uuid.UUID | None:
    """Resolve the user's institution UUID via explicit FK or college enum fallback."""
    if user.institution_id is not None:
        return user.institution_id
    if user.college is not None:
        return db.scalar(select(Institution.id).where(Institution.code == user.college.value))
    return None


def can_access_institution(db: Session, user: User, institution_id: uuid.UUID) -> bool:
    """PD-07 isolation guard: global admins access all institutions; scoped users only their own."""
    user_inst_id = resolve_user_institution_id(db, user)
    if user.role == UserRole.ADMIN and user_inst_id is None:
        return True
    return user_inst_id is not None and user_inst_id == institution_id


def assert_institution_access(db: Session, user: User, institution_id: uuid.UUID) -> None:
    """Raise 403 Forbidden if the user cannot access records in the target institution."""
    if not can_access_institution(db, user, institution_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cross-institution access is forbidden",
        )


def require_institution_scope(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> uuid.UUID | None:
    """FastAPI dependency returning caller's institution UUID (or None for global ADMIN)."""
    inst_id = resolve_user_institution_id(db, current_user)
    if inst_id is None and current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is not associated with an active institution",
        )
    return inst_id


def is_approved_faculty(user: User) -> bool:
    """Only promoted FACULTY users pass; pending-faculty STUDENT accounts return False."""
    return user.role == UserRole.FACULTY


def require_roles(*allowed_roles: UserRole) -> Callable:
    """FastAPI dependency enforcing membership in at least one primary UserRole."""
    allowed_set = set(allowed_roles)

    def role_dependency(current_user: Annotated[User, Depends(get_current_user)]) -> User:
        if current_user.role not in allowed_set:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions",
            )
        return current_user

    return role_dependency


require_approved_faculty = require_roles(UserRole.FACULTY)


def get_active_designations(
    db: Session,
    user_id: uuid.UUID,
    institution_id: uuid.UUID | None = None,
) -> list[tuple[UserDesignation, Designation]]:
    """Return active (non-revoked) scoped designations held by the user."""
    stmt = (
        select(UserDesignation, Designation)
        .join(Designation, Designation.id == UserDesignation.designation_id)
        .where(
            UserDesignation.user_id == user_id,
            UserDesignation.revoked_at.is_(None),
        )
    )
    if institution_id is not None:
        stmt = stmt.where(UserDesignation.institution_id == institution_id)
    return list(db.execute(stmt).all())


def has_designation(
    db: Session,
    user: User,
    code: str,
    *,
    institution_id: uuid.UUID | None = None,
    department_id: uuid.UUID | None = None,
    class_id: uuid.UUID | None = None,
    scope_label: str | None = None,
) -> bool:
    """PD-14 scoped designation policy check (staff roles only)."""
    if user.role not in {UserRole.FACULTY, UserRole.ADMIN}:
        return False

    target_inst = institution_id or resolve_user_institution_id(db, user)
    stmt = (
        select(UserDesignation.id)
        .join(Designation, Designation.id == UserDesignation.designation_id)
        .where(
            UserDesignation.user_id == user.id,
            UserDesignation.revoked_at.is_(None),
            Designation.code == code.upper(),
        )
    )
    if target_inst is not None:
        stmt = stmt.where(UserDesignation.institution_id == target_inst)
    if department_id is not None:
        stmt = stmt.where(UserDesignation.department_id == department_id)
    if class_id is not None:
        stmt = stmt.where(UserDesignation.class_id == class_id)
    if scope_label is not None:
        stmt = stmt.where(UserDesignation.scope_label == scope_label)

    return db.scalar(stmt) is not None


def require_designation(code: str, *, allow_admin: bool = True) -> Callable:
    """FastAPI dependency requiring an active designation code (and optionally allowing ADMIN)."""

    def designation_dependency(
        db: Annotated[Session, Depends(get_db)],
        current_user: Annotated[User, Depends(get_current_user)],
    ) -> User:
        if allow_admin and current_user.role == UserRole.ADMIN:
            return current_user
        if not has_designation(db, current_user, code):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Requires active designation: {code.upper()}",
            )
        return current_user

    return designation_dependency


def is_student_enrolled_in_class(db: Session, user: User, class_id: uuid.UUID) -> bool:
    """True when the user has an ACTIVE enrolment row for the target class inside their institution."""
    if user.role != UserRole.STUDENT:
        return False
    user_inst_id = resolve_user_institution_id(db, user)
    if user_inst_id is None:
        return False

    stmt = (
        select(Enrolment.id)
        .join(StudentProfile, StudentProfile.id == Enrolment.student_id)
        .where(
            StudentProfile.user_id == user.id,
            Enrolment.institution_id == user_inst_id,
            Enrolment.class_id == class_id,
            Enrolment.status == "ACTIVE",
        )
    )
    return db.scalar(stmt) is not None


def is_faculty_assigned(
    db: Session,
    user: User,
    *,
    class_id: uuid.UUID | None = None,
    subject_id: uuid.UUID | None = None,
) -> bool:
    """True when an approved FACULTY user has a matching FacultyAssignment."""
    if not is_approved_faculty(user):
        return False
    user_inst_id = resolve_user_institution_id(db, user)
    if user_inst_id is None:
        return False

    stmt = (
        select(FacultyAssignment.id)
        .join(FacultyProfile, FacultyProfile.id == FacultyAssignment.faculty_id)
        .where(
            FacultyProfile.user_id == user.id,
            FacultyAssignment.institution_id == user_inst_id,
        )
    )
    if class_id is not None:
        stmt = stmt.where(FacultyAssignment.class_id == class_id)
    if subject_id is not None:
        stmt = stmt.where(FacultyAssignment.subject_id == subject_id)

    return db.scalar(stmt) is not None


def can_read_class(db: Session, user: User, academic_class: AcademicClass) -> bool:
    """Unified class visibility check across ADMIN, FACULTY (+ designations), and enrolled STUDENT."""
    if not can_access_institution(db, user, academic_class.institution_id):
        return False
    if user.role == UserRole.ADMIN:
        return True
    if is_approved_faculty(user):
        if is_faculty_assigned(db, user, class_id=academic_class.id):
            return True
        if has_designation(db, user, "DEAN", institution_id=academic_class.institution_id):
            return True
        if has_designation(
            db, user, "CLASS_COORDINATOR", institution_id=academic_class.institution_id, class_id=academic_class.id
        ):
            return True
        return False
    return is_student_enrolled_in_class(db, user, academic_class.id)
