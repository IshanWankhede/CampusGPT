"""Service layer for academic structure management, institution scoping, and summaries."""

from datetime import datetime, timezone
import uuid

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth import repository as auth_repository
from app.models.academic import (
    AcademicClass,
    AcademicYear,
    Branch,
    Department,
    Enrolment,
    FacultyAssignment,
    FacultyProfile,
    Institution,
    Program,
    Semester,
    StudentProfile,
    Subject,
)
from app.models.designation import Designation, UserDesignation
from app.models.role_request import RoleRequest, RoleRequestStatus
from app.models.user import User, UserRole
from app.policies import (
    assert_institution_access,
    get_active_designations,
    is_approved_faculty,
    resolve_user_institution_id,
)
from app.structure.schemas import (
    AcademicClassCreate,
    AcademicYearCreate,
    ActiveDesignationSummary,
    AdminStructureCounts,
    BranchCreate,
    DashboardSummaryResponse,
    DepartmentCreate,
    EnrolmentCreate,
    FacultyAssignmentCreate,
    FacultyProfileCreate,
    InstitutionCreate,
    InstitutionResponse,
    ProgramCreate,
    SemesterCreate,
    StudentProfileCreate,
    SubjectCreate,
    UserDesignationGrant,
)


def resolve_target_institution_id(
    db: Session,
    actor: User,
    requested_institution_id: uuid.UUID | None,
) -> uuid.UUID:
    """Resolve and authorize the target institution_id for an admin write operation."""
    actor_inst_id = resolve_user_institution_id(db, actor)
    target_id = requested_institution_id if requested_institution_id is not None else actor_inst_id
    if target_id is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="institution_id is required for a global administrator",
        )
    assert_institution_access(db, actor, target_id)
    inst = db.get(Institution, target_id)
    if inst is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Institution not found")
    return inst.id


def _get_scoped_entity(
    db: Session,
    model: type,
    entity_id: uuid.UUID,
    institution_id: uuid.UUID,
    label: str,
):
    entity = db.get(model, entity_id)
    if entity is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"{label} not found")
    if getattr(entity, "institution_id", None) != institution_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"{label} belongs to a different institution",
        )
    return entity


def _commit_or_conflict(db: Session, entity, conflict_detail: str):
    db.add(entity)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=conflict_detail) from exc
    db.refresh(entity)
    return entity


def create_institution(db: Session, payload: InstitutionCreate) -> Institution:
    inst = Institution(code=payload.code.strip().upper(), name=payload.name.strip())
    return _commit_or_conflict(db, inst, f"Institution code '{inst.code}' already exists")


def create_department(db: Session, actor: User, payload: DepartmentCreate) -> Department:
    inst_id = resolve_target_institution_id(db, actor, payload.institution_id)
    dept = Department(institution_id=inst_id, code=payload.code.strip().upper(), name=payload.name.strip())
    return _commit_or_conflict(db, dept, f"Department code '{dept.code}' already exists in this institution")


def create_program(db: Session, actor: User, payload: ProgramCreate) -> Program:
    inst_id = resolve_target_institution_id(db, actor, payload.institution_id)
    _get_scoped_entity(db, Department, payload.department_id, inst_id, "Department")
    prog = Program(
        institution_id=inst_id,
        department_id=payload.department_id,
        code=payload.code.strip().upper(),
        name=payload.name.strip(),
        duration_years=payload.duration_years,
    )
    return _commit_or_conflict(db, prog, f"Program code '{prog.code}' already exists in this institution")


def create_branch(db: Session, actor: User, payload: BranchCreate) -> Branch:
    inst_id = resolve_target_institution_id(db, actor, payload.institution_id)
    _get_scoped_entity(db, Department, payload.department_id, inst_id, "Department")
    _get_scoped_entity(db, Program, payload.program_id, inst_id, "Program")
    branch = Branch(
        institution_id=inst_id,
        department_id=payload.department_id,
        program_id=payload.program_id,
        code=payload.code.strip().upper(),
        name=payload.name.strip(),
    )
    return _commit_or_conflict(db, branch, f"Branch code '{branch.code}' already exists in this institution")


def create_academic_year(db: Session, actor: User, payload: AcademicYearCreate) -> AcademicYear:
    inst_id = resolve_target_institution_id(db, actor, payload.institution_id)
    if payload.ends_on <= payload.starts_on:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="ends_on must be after starts_on")
    ay = AcademicYear(
        institution_id=inst_id,
        label=payload.label.strip(),
        starts_on=payload.starts_on,
        ends_on=payload.ends_on,
        is_current=payload.is_current,
    )
    return _commit_or_conflict(db, ay, f"Academic year '{ay.label}' already exists in this institution")


def create_semester(db: Session, actor: User, payload: SemesterCreate) -> Semester:
    inst_id = resolve_target_institution_id(db, actor, payload.institution_id)
    _get_scoped_entity(db, AcademicYear, payload.academic_year_id, inst_id, "AcademicYear")
    sem = Semester(
        institution_id=inst_id,
        academic_year_id=payload.academic_year_id,
        number=payload.number,
        label=payload.label.strip(),
        starts_on=payload.starts_on,
        ends_on=payload.ends_on,
        is_current=payload.is_current,
    )
    return _commit_or_conflict(db, sem, "Semester already exists for this academic year")


def create_subject(db: Session, actor: User, payload: SubjectCreate) -> Subject:
    inst_id = resolve_target_institution_id(db, actor, payload.institution_id)
    _get_scoped_entity(db, Branch, payload.branch_id, inst_id, "Branch")
    _get_scoped_entity(db, Semester, payload.semester_id, inst_id, "Semester")
    subj = Subject(
        institution_id=inst_id,
        branch_id=payload.branch_id,
        semester_id=payload.semester_id,
        code=payload.code.strip().upper(),
        name=payload.name.strip(),
        credits=payload.credits,
    )
    return _commit_or_conflict(db, subj, f"Subject code '{subj.code}' already exists for this branch and semester")


def create_class(db: Session, actor: User, payload: AcademicClassCreate) -> AcademicClass:
    inst_id = resolve_target_institution_id(db, actor, payload.institution_id)
    _get_scoped_entity(db, Branch, payload.branch_id, inst_id, "Branch")
    _get_scoped_entity(db, AcademicYear, payload.academic_year_id, inst_id, "AcademicYear")
    _get_scoped_entity(db, Semester, payload.semester_id, inst_id, "Semester")
    cls = AcademicClass(
        institution_id=inst_id,
        branch_id=payload.branch_id,
        academic_year_id=payload.academic_year_id,
        semester_id=payload.semester_id,
        name=payload.name.strip(),
        section=payload.section.strip() if payload.section else None,
    )
    return _commit_or_conflict(db, cls, f"Class '{cls.name}' already exists for this branch and semester")


def create_student_profile(db: Session, actor: User, payload: StudentProfileCreate) -> StudentProfile:
    inst_id = resolve_target_institution_id(db, actor, payload.institution_id)
    target_user = db.get(User, payload.user_id)
    if target_user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    if target_user.role != UserRole.STUDENT:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Student profile can only be created for a STUDENT account",
        )
    target_inst = resolve_user_institution_id(db, target_user)
    if target_inst is not None and target_inst != inst_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="User belongs to a different institution")
    if payload.department_id:
        _get_scoped_entity(db, Department, payload.department_id, inst_id, "Department")
    if payload.program_id:
        _get_scoped_entity(db, Program, payload.program_id, inst_id, "Program")
    if payload.branch_id:
        _get_scoped_entity(db, Branch, payload.branch_id, inst_id, "Branch")
    if payload.academic_year_id:
        _get_scoped_entity(db, AcademicYear, payload.academic_year_id, inst_id, "AcademicYear")
    if payload.semester_id:
        _get_scoped_entity(db, Semester, payload.semester_id, inst_id, "Semester")

    profile = StudentProfile(
        user_id=target_user.id,
        institution_id=inst_id,
        department_id=payload.department_id,
        program_id=payload.program_id,
        branch_id=payload.branch_id,
        academic_year_id=payload.academic_year_id,
        semester_id=payload.semester_id,
        roll_no=payload.roll_no,
        prn=payload.prn,
    )
    return _commit_or_conflict(db, profile, "Student profile already exists for this user")


def create_faculty_profile(db: Session, actor: User, payload: FacultyProfileCreate) -> FacultyProfile:
    inst_id = resolve_target_institution_id(db, actor, payload.institution_id)
    target_user = db.get(User, payload.user_id)
    if target_user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    if target_user.role != UserRole.FACULTY:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Faculty profile requires an approved FACULTY account",
        )
    target_inst = resolve_user_institution_id(db, target_user)
    if target_inst is not None and target_inst != inst_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="User belongs to a different institution")
    if payload.department_id:
        _get_scoped_entity(db, Department, payload.department_id, inst_id, "Department")

    profile = FacultyProfile(
        user_id=target_user.id,
        institution_id=inst_id,
        department_id=payload.department_id,
        employee_code=payload.employee_code,
        title=payload.title,
    )
    return _commit_or_conflict(db, profile, "Faculty profile already exists for this user")


def create_enrolment(db: Session, actor: User, payload: EnrolmentCreate) -> Enrolment:
    inst_id = resolve_target_institution_id(db, actor, payload.institution_id)
    _get_scoped_entity(db, StudentProfile, payload.student_id, inst_id, "StudentProfile")
    _get_scoped_entity(db, AcademicClass, payload.class_id, inst_id, "AcademicClass")
    _get_scoped_entity(db, Semester, payload.semester_id, inst_id, "Semester")
    enrolment = Enrolment(
        institution_id=inst_id,
        student_id=payload.student_id,
        class_id=payload.class_id,
        semester_id=payload.semester_id,
        status=payload.status.strip().upper(),
    )
    return _commit_or_conflict(db, enrolment, "Student is already enrolled in this class for this semester")


def create_faculty_assignment(db: Session, actor: User, payload: FacultyAssignmentCreate) -> FacultyAssignment:
    inst_id = resolve_target_institution_id(db, actor, payload.institution_id)
    fp = _get_scoped_entity(db, FacultyProfile, payload.faculty_id, inst_id, "FacultyProfile")
    faculty_user = db.get(User, fp.user_id)
    if faculty_user is None or not is_approved_faculty(faculty_user):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot assign teaching load to an unapproved faculty user",
        )
    _get_scoped_entity(db, Subject, payload.subject_id, inst_id, "Subject")
    _get_scoped_entity(db, AcademicClass, payload.class_id, inst_id, "AcademicClass")
    _get_scoped_entity(db, Semester, payload.semester_id, inst_id, "Semester")
    assignment = FacultyAssignment(
        institution_id=inst_id,
        faculty_id=payload.faculty_id,
        subject_id=payload.subject_id,
        class_id=payload.class_id,
        semester_id=payload.semester_id,
    )
    return _commit_or_conflict(db, assignment, "Faculty assignment already exists for this subject/class/semester")


def grant_user_designation(db: Session, actor: User, payload: UserDesignationGrant) -> UserDesignation:
    inst_id = resolve_target_institution_id(db, actor, payload.institution_id)
    target_user = db.get(User, payload.user_id)
    if target_user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    if target_user.role not in {UserRole.FACULTY, UserRole.ADMIN}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Designations can only be granted to FACULTY or ADMIN accounts",
        )
    target_inst = resolve_user_institution_id(db, target_user)
    if target_inst is not None and target_inst != inst_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="User belongs to a different institution")

    desig = db.scalar(select(Designation).where(Designation.code == payload.designation_code.strip().upper()))
    if desig is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Designation not found")

    if payload.department_id:
        _get_scoped_entity(db, Department, payload.department_id, inst_id, "Department")
    if payload.class_id:
        _get_scoped_entity(db, AcademicClass, payload.class_id, inst_id, "AcademicClass")

    grant = UserDesignation(
        institution_id=inst_id,
        user_id=target_user.id,
        designation_id=desig.id,
        department_id=payload.department_id,
        class_id=payload.class_id,
        scope_label=payload.scope_label,
        granted_by=actor.id,
    )
    db.add(grant)
    db.commit()
    db.refresh(grant)
    return grant


def revoke_user_designation(db: Session, actor: User, grant_id: uuid.UUID) -> UserDesignation:
    grant = db.get(UserDesignation, grant_id)
    if grant is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Designation grant not found")
    assert_institution_access(db, actor, grant.institution_id)
    if grant.revoked_at is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Designation is already revoked")
    grant.revoked_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(grant)
    return grant


def build_dashboard_summary(db: Session, current_user: User) -> DashboardSummaryResponse:
    """Build role-scoped, zero-mock dashboard summary for Student, Faculty, or Admin."""
    inst_id = resolve_user_institution_id(db, current_user)
    inst = db.get(Institution, inst_id) if inst_id else None
    inst_resp = InstitutionResponse.model_validate(inst) if inst else None

    pending_req = auth_repository.get_pending_role_request_for_user(db, current_user.id)
    is_pending_faculty = bool(
        current_user.role == UserRole.STUDENT
        and pending_req is not None
        and pending_req.status == RoleRequestStatus.PENDING
        and pending_req.requested_role == UserRole.FACULTY
    )

    active_desigs = [
        ActiveDesignationSummary(
            code=desig.code,
            name=desig.name,
            scope_type=desig.scope_type,
            department_id=grant.department_id,
            class_id=grant.class_id,
            scope_label=grant.scope_label,
        )
        for grant, desig in get_active_designations(db, current_user.id, institution_id=inst_id)
    ]

    summary = DashboardSummaryResponse(
        role=current_user.role,
        is_pending_faculty=is_pending_faculty,
        institution=inst_resp,
        active_designations=active_desigs,
    )

    if current_user.role == UserRole.STUDENT:
        sp = db.scalar(select(StudentProfile).where(StudentProfile.user_id == current_user.id))
        if sp is not None:
            summary.student_profile = sp
            summary.enrolments_count = (
                db.scalar(
                    select(func.count(Enrolment.id)).where(
                        Enrolment.student_id == sp.id, Enrolment.status == "ACTIVE"
                    )
                )
                or 0
            )
    elif current_user.role == UserRole.FACULTY:
        fp = db.scalar(select(FacultyProfile).where(FacultyProfile.user_id == current_user.id))
        if fp is not None:
            summary.faculty_profile = fp
            summary.faculty_assignments_count = (
                db.scalar(select(func.count(FacultyAssignment.id)).where(FacultyAssignment.faculty_id == fp.id))
                or 0
            )
    elif current_user.role == UserRole.ADMIN:
        def _count(model):
            stmt = select(func.count(model.id))
            if inst_id is not None and hasattr(model, "institution_id"):
                stmt = stmt.where(model.institution_id == inst_id)
            return db.scalar(stmt) or 0

        pending_stmt = select(func.count(RoleRequest.id)).where(RoleRequest.status == RoleRequestStatus.PENDING)
        summary.admin_counts = AdminStructureCounts(
            departments_count=_count(Department),
            programs_count=_count(Program),
            branches_count=_count(Branch),
            classes_count=_count(AcademicClass),
            subjects_count=_count(Subject),
            pending_role_requests_count=db.scalar(pending_stmt) or 0,
        )

    return summary
