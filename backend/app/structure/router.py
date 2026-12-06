"""Routers for academic structure administration and role-scoped reads (P05)."""

from typing import Annotated
import uuid

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.audit.service import record_audit_event
from app.core.dependencies import get_current_user, require_role
from app.database.session import get_db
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
from app.models.designation import Designation
from app.models.user import User, UserRole
from app.policies import (
    assert_institution_access,
    can_read_class,
    has_designation,
    is_approved_faculty,
    require_approved_faculty,
    require_institution_scope,
    require_roles,
)
from app.structure import service
from app.structure.schemas import (
    AcademicClassCreate,
    AcademicClassResponse,
    AcademicYearCreate,
    AcademicYearResponse,
    BranchCreate,
    BranchResponse,
    DashboardSummaryResponse,
    DepartmentCreate,
    DepartmentResponse,
    DesignationResponse,
    EnrolmentCreate,
    EnrolmentResponse,
    FacultyAssignmentCreate,
    FacultyAssignmentResponse,
    FacultyProfileCreate,
    FacultyProfileResponse,
    InstitutionCreate,
    InstitutionResponse,
    ProgramCreate,
    ProgramResponse,
    SemesterCreate,
    SemesterResponse,
    StudentProfileCreate,
    StudentProfileResponse,
    SubjectCreate,
    SubjectResponse,
    UserDesignationGrant,
    UserDesignationResponse,
)

DbSession = Annotated[Session, Depends(get_db)]
AdminUser = Annotated[User, Depends(require_role(UserRole.ADMIN))]
CurrentUser = Annotated[User, Depends(get_current_user)]
StudentUser = Annotated[User, Depends(require_roles(UserRole.STUDENT))]
ApprovedFacultyUser = Annotated[User, Depends(require_approved_faculty)]
InstitutionScope = Annotated[uuid.UUID | None, Depends(require_institution_scope)]

admin_structure_router = APIRouter(prefix="/api/v1/admin", tags=["admin-structure"])
structure_router = APIRouter(prefix="/api/v1/structure", tags=["structure"])


def _audit_admin_mutation(
    *,
    action: str,
    admin_user: User,
    target_type: str,
    target_id: uuid.UUID,
    request: Request,
    db: Session,
    institution_id: uuid.UUID | None = None,
    code: str | None = None,
    designation_code: str | None = None,
    target_user_id: uuid.UUID | None = None,
) -> None:
    record_audit_event(
        action=action,
        outcome="SUCCESS",
        actor_id=admin_user.id,
        target_type=target_type,
        target_id=target_id,
        request=request,
        metadata={
            "institution_id": institution_id,
            "code": code,
            "designation_code": designation_code,
            "target_user_id": target_user_id,
        },
        db=db,
    )


def _list_scoped(db: Session, model, inst_scope: uuid.UUID | None, requested_inst_id: uuid.UUID | None, current_user: User):
    target_inst = requested_inst_id if requested_inst_id is not None else inst_scope
    stmt = select(model)
    if target_inst is not None:
        assert_institution_access(db, current_user, target_inst)
        stmt = stmt.where(model.institution_id == target_inst)
    return list(db.scalars(stmt).all())


# ==============================================================================
# ADMIN STRUCTURE MUTATIONS (ADMIN ONLY, AUDITED, INSTITUTION-SCOPED)
# ==============================================================================


@admin_structure_router.post("/institutions", response_model=InstitutionResponse, status_code=status.HTTP_201_CREATED)
def admin_create_institution(
    payload: InstitutionCreate,
    current_admin: AdminUser,
    db: DbSession,
    request: Request,
) -> InstitutionResponse:
    if current_admin.institution_id is not None:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only global administrators can add institutions")
    inst = service.create_institution(db, payload)
    _audit_admin_mutation(
        action="STRUCTURE_INSTITUTION_CREATED",
        admin_user=current_admin,
        target_type="INSTITUTION",
        target_id=inst.id,
        request=request,
        db=db,
        institution_id=inst.id,
        code=inst.code,
    )
    return InstitutionResponse.model_validate(inst)


@admin_structure_router.post("/departments", response_model=DepartmentResponse, status_code=status.HTTP_201_CREATED)
def admin_create_department(
    payload: DepartmentCreate,
    current_admin: AdminUser,
    db: DbSession,
    request: Request,
) -> DepartmentResponse:
    dept = service.create_department(db, current_admin, payload)
    _audit_admin_mutation(
        action="STRUCTURE_DEPARTMENT_CREATED",
        admin_user=current_admin,
        target_type="DEPARTMENT",
        target_id=dept.id,
        request=request,
        db=db,
        institution_id=dept.institution_id,
        code=dept.code,
    )
    return DepartmentResponse.model_validate(dept)


@admin_structure_router.post("/programs", response_model=ProgramResponse, status_code=status.HTTP_201_CREATED)
def admin_create_program(
    payload: ProgramCreate,
    current_admin: AdminUser,
    db: DbSession,
    request: Request,
) -> ProgramResponse:
    prog = service.create_program(db, current_admin, payload)
    _audit_admin_mutation(
        action="STRUCTURE_PROGRAM_CREATED",
        admin_user=current_admin,
        target_type="PROGRAM",
        target_id=prog.id,
        request=request,
        db=db,
        institution_id=prog.institution_id,
        code=prog.code,
    )
    return ProgramResponse.model_validate(prog)


@admin_structure_router.post("/branches", response_model=BranchResponse, status_code=status.HTTP_201_CREATED)
def admin_create_branch(
    payload: BranchCreate,
    current_admin: AdminUser,
    db: DbSession,
    request: Request,
) -> BranchResponse:
    branch = service.create_branch(db, current_admin, payload)
    _audit_admin_mutation(
        action="STRUCTURE_BRANCH_CREATED",
        admin_user=current_admin,
        target_type="BRANCH",
        target_id=branch.id,
        request=request,
        db=db,
        institution_id=branch.institution_id,
        code=branch.code,
    )
    return BranchResponse.model_validate(branch)


@admin_structure_router.post("/academic-years", response_model=AcademicYearResponse, status_code=status.HTTP_201_CREATED)
def admin_create_academic_year(
    payload: AcademicYearCreate,
    current_admin: AdminUser,
    db: DbSession,
    request: Request,
) -> AcademicYearResponse:
    ay = service.create_academic_year(db, current_admin, payload)
    _audit_admin_mutation(
        action="STRUCTURE_ACADEMIC_YEAR_CREATED",
        admin_user=current_admin,
        target_type="ACADEMIC_YEAR",
        target_id=ay.id,
        request=request,
        db=db,
        institution_id=ay.institution_id,
        code=ay.label,
    )
    return AcademicYearResponse.model_validate(ay)


@admin_structure_router.post("/semesters", response_model=SemesterResponse, status_code=status.HTTP_201_CREATED)
def admin_create_semester(
    payload: SemesterCreate,
    current_admin: AdminUser,
    db: DbSession,
    request: Request,
) -> SemesterResponse:
    sem = service.create_semester(db, current_admin, payload)
    _audit_admin_mutation(
        action="STRUCTURE_SEMESTER_CREATED",
        admin_user=current_admin,
        target_type="SEMESTER",
        target_id=sem.id,
        request=request,
        db=db,
        institution_id=sem.institution_id,
        code=sem.label,
    )
    return SemesterResponse.model_validate(sem)


@admin_structure_router.post("/subjects", response_model=SubjectResponse, status_code=status.HTTP_201_CREATED)
def admin_create_subject(
    payload: SubjectCreate,
    current_admin: AdminUser,
    db: DbSession,
    request: Request,
) -> SubjectResponse:
    subj = service.create_subject(db, current_admin, payload)
    _audit_admin_mutation(
        action="STRUCTURE_SUBJECT_CREATED",
        admin_user=current_admin,
        target_type="SUBJECT",
        target_id=subj.id,
        request=request,
        db=db,
        institution_id=subj.institution_id,
        code=subj.code,
    )
    return SubjectResponse.model_validate(subj)


@admin_structure_router.post("/classes", response_model=AcademicClassResponse, status_code=status.HTTP_201_CREATED)
def admin_create_class(
    payload: AcademicClassCreate,
    current_admin: AdminUser,
    db: DbSession,
    request: Request,
) -> AcademicClassResponse:
    cls = service.create_class(db, current_admin, payload)
    _audit_admin_mutation(
        action="STRUCTURE_CLASS_CREATED",
        admin_user=current_admin,
        target_type="CLASS",
        target_id=cls.id,
        request=request,
        db=db,
        institution_id=cls.institution_id,
        code=cls.name,
    )
    return AcademicClassResponse.model_validate(cls)


@admin_structure_router.post(
    "/student-profiles", response_model=StudentProfileResponse, status_code=status.HTTP_201_CREATED
)
def admin_create_student_profile(
    payload: StudentProfileCreate,
    current_admin: AdminUser,
    db: DbSession,
    request: Request,
) -> StudentProfileResponse:
    sp = service.create_student_profile(db, current_admin, payload)
    _audit_admin_mutation(
        action="STRUCTURE_STUDENT_PROFILE_CREATED",
        admin_user=current_admin,
        target_type="STUDENT_PROFILE",
        target_id=sp.id,
        request=request,
        db=db,
        institution_id=sp.institution_id,
        target_user_id=sp.user_id,
    )
    return StudentProfileResponse.model_validate(sp)


@admin_structure_router.post(
    "/faculty-profiles", response_model=FacultyProfileResponse, status_code=status.HTTP_201_CREATED
)
def admin_create_faculty_profile(
    payload: FacultyProfileCreate,
    current_admin: AdminUser,
    db: DbSession,
    request: Request,
) -> FacultyProfileResponse:
    fp = service.create_faculty_profile(db, current_admin, payload)
    _audit_admin_mutation(
        action="STRUCTURE_FACULTY_PROFILE_CREATED",
        admin_user=current_admin,
        target_type="FACULTY_PROFILE",
        target_id=fp.id,
        request=request,
        db=db,
        institution_id=fp.institution_id,
        target_user_id=fp.user_id,
    )
    return FacultyProfileResponse.model_validate(fp)


@admin_structure_router.post("/enrolments", response_model=EnrolmentResponse, status_code=status.HTTP_201_CREATED)
def admin_create_enrolment(
    payload: EnrolmentCreate,
    current_admin: AdminUser,
    db: DbSession,
    request: Request,
) -> EnrolmentResponse:
    enrolment = service.create_enrolment(db, current_admin, payload)
    _audit_admin_mutation(
        action="STRUCTURE_ENROLMENT_CREATED",
        admin_user=current_admin,
        target_type="ENROLMENT",
        target_id=enrolment.id,
        request=request,
        db=db,
        institution_id=enrolment.institution_id,
    )
    return EnrolmentResponse.model_validate(enrolment)


@admin_structure_router.post(
    "/faculty-assignments", response_model=FacultyAssignmentResponse, status_code=status.HTTP_201_CREATED
)
def admin_create_faculty_assignment(
    payload: FacultyAssignmentCreate,
    current_admin: AdminUser,
    db: DbSession,
    request: Request,
) -> FacultyAssignmentResponse:
    assignment = service.create_faculty_assignment(db, current_admin, payload)
    _audit_admin_mutation(
        action="STRUCTURE_FACULTY_ASSIGNMENT_CREATED",
        admin_user=current_admin,
        target_type="FACULTY_ASSIGNMENT",
        target_id=assignment.id,
        request=request,
        db=db,
        institution_id=assignment.institution_id,
    )
    return FacultyAssignmentResponse.model_validate(assignment)


@admin_structure_router.get("/designations", response_model=list[DesignationResponse])
def admin_list_designations(_: AdminUser, db: DbSession) -> list[DesignationResponse]:
    items = list(db.scalars(select(Designation).order_by(Designation.code)).all())
    return [DesignationResponse.model_validate(d) for d in items]


@admin_structure_router.post(
    "/user-designations", response_model=UserDesignationResponse, status_code=status.HTTP_201_CREATED
)
def admin_grant_designation(
    payload: UserDesignationGrant,
    current_admin: AdminUser,
    db: DbSession,
    request: Request,
) -> UserDesignationResponse:
    grant = service.grant_user_designation(db, current_admin, payload)
    _audit_admin_mutation(
        action="DESIGNATION_GRANTED",
        admin_user=current_admin,
        target_type="USER_DESIGNATION",
        target_id=grant.id,
        request=request,
        db=db,
        institution_id=grant.institution_id,
        designation_code=payload.designation_code.upper(),
        target_user_id=grant.user_id,
    )
    return UserDesignationResponse.model_validate(grant)


@admin_structure_router.post("/user-designations/{grant_id}/revoke", response_model=UserDesignationResponse)
def admin_revoke_designation(
    grant_id: uuid.UUID,
    current_admin: AdminUser,
    db: DbSession,
    request: Request,
) -> UserDesignationResponse:
    grant = service.revoke_user_designation(db, current_admin, grant_id)
    _audit_admin_mutation(
        action="DESIGNATION_REVOKED",
        admin_user=current_admin,
        target_type="USER_DESIGNATION",
        target_id=grant.id,
        request=request,
        db=db,
        institution_id=grant.institution_id,
        target_user_id=grant.user_id,
    )
    return UserDesignationResponse.model_validate(grant)


# ==============================================================================
# ROLE-SCOPED READ ENDPOINTS (/api/v1/structure/*)
# ==============================================================================


@structure_router.get("/dashboard-summary", response_model=DashboardSummaryResponse)
def get_dashboard_summary(current_user: CurrentUser, db: DbSession) -> DashboardSummaryResponse:
    return service.build_dashboard_summary(db, current_user)


@structure_router.get("/institutions", response_model=list[InstitutionResponse])
def list_institutions(
    current_user: CurrentUser,
    inst_scope: InstitutionScope,
    db: DbSession,
) -> list[InstitutionResponse]:
    stmt = select(Institution).order_by(Institution.code)
    if inst_scope is not None:
        stmt = stmt.where(Institution.id == inst_scope)
    return [InstitutionResponse.model_validate(i) for i in db.scalars(stmt).all()]


@structure_router.get("/departments", response_model=list[DepartmentResponse])
def list_departments(
    current_user: CurrentUser,
    inst_scope: InstitutionScope,
    db: DbSession,
    institution_id: uuid.UUID | None = None,
) -> list[DepartmentResponse]:
    items = _list_scoped(db, Department, inst_scope, institution_id, current_user)
    return [DepartmentResponse.model_validate(i) for i in items]


@structure_router.get("/programs", response_model=list[ProgramResponse])
def list_programs(
    current_user: CurrentUser,
    inst_scope: InstitutionScope,
    db: DbSession,
    institution_id: uuid.UUID | None = None,
) -> list[ProgramResponse]:
    items = _list_scoped(db, Program, inst_scope, institution_id, current_user)
    return [ProgramResponse.model_validate(i) for i in items]


@structure_router.get("/branches", response_model=list[BranchResponse])
def list_branches(
    current_user: CurrentUser,
    inst_scope: InstitutionScope,
    db: DbSession,
    institution_id: uuid.UUID | None = None,
) -> list[BranchResponse]:
    items = _list_scoped(db, Branch, inst_scope, institution_id, current_user)
    return [BranchResponse.model_validate(i) for i in items]


@structure_router.get("/academic-years", response_model=list[AcademicYearResponse])
def list_academic_years(
    current_user: CurrentUser,
    inst_scope: InstitutionScope,
    db: DbSession,
    institution_id: uuid.UUID | None = None,
) -> list[AcademicYearResponse]:
    items = _list_scoped(db, AcademicYear, inst_scope, institution_id, current_user)
    return [AcademicYearResponse.model_validate(i) for i in items]


@structure_router.get("/semesters", response_model=list[SemesterResponse])
def list_semesters(
    current_user: CurrentUser,
    inst_scope: InstitutionScope,
    db: DbSession,
    institution_id: uuid.UUID | None = None,
) -> list[SemesterResponse]:
    items = _list_scoped(db, Semester, inst_scope, institution_id, current_user)
    return [SemesterResponse.model_validate(i) for i in items]


@structure_router.get("/subjects", response_model=list[SubjectResponse])
def list_subjects(
    current_user: CurrentUser,
    inst_scope: InstitutionScope,
    db: DbSession,
    institution_id: uuid.UUID | None = None,
) -> list[SubjectResponse]:
    items = _list_scoped(db, Subject, inst_scope, institution_id, current_user)
    return [SubjectResponse.model_validate(i) for i in items]


@structure_router.get("/classes", response_model=list[AcademicClassResponse])
def list_classes(
    current_user: CurrentUser,
    inst_scope: InstitutionScope,
    db: DbSession,
    institution_id: uuid.UUID | None = None,
) -> list[AcademicClassResponse]:
    target_inst = institution_id if institution_id is not None else inst_scope
    if target_inst is not None:
        assert_institution_access(db, current_user, target_inst)

    if current_user.role == UserRole.ADMIN:
        items = _list_scoped(db, AcademicClass, inst_scope, institution_id, current_user)
        return [AcademicClassResponse.model_validate(c) for c in items]

    if is_approved_faculty(current_user):
        if target_inst and has_designation(db, current_user, "DEAN", institution_id=target_inst):
            items = _list_scoped(db, AcademicClass, inst_scope, institution_id, current_user)
            return [AcademicClassResponse.model_validate(c) for c in items]
        fp = db.scalar(select(FacultyProfile).where(FacultyProfile.user_id == current_user.id))
        if fp is None:
            return []
        stmt = (
            select(AcademicClass)
            .join(FacultyAssignment, FacultyAssignment.class_id == AcademicClass.id)
            .where(FacultyAssignment.faculty_id == fp.id)
            .distinct()
        )
        return [AcademicClassResponse.model_validate(c) for c in db.scalars(stmt).all()]

    sp = db.scalar(select(StudentProfile).where(StudentProfile.user_id == current_user.id))
    if sp is None:
        return []
    stmt = (
        select(AcademicClass)
        .join(Enrolment, Enrolment.class_id == AcademicClass.id)
        .where(Enrolment.student_id == sp.id, Enrolment.status == "ACTIVE")
        .distinct()
    )
    return [AcademicClassResponse.model_validate(c) for c in db.scalars(stmt).all()]


@structure_router.get("/classes/{class_id}", response_model=AcademicClassResponse)
def get_class_detail(
    class_id: uuid.UUID,
    current_user: CurrentUser,
    db: DbSession,
) -> AcademicClassResponse:
    academic_class = db.get(AcademicClass, class_id)
    if academic_class is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Class not found")
    if not can_read_class(db, current_user, academic_class):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions for this class")
    return AcademicClassResponse.model_validate(academic_class)


@structure_router.get("/my-enrolments", response_model=list[EnrolmentResponse])
def list_my_enrolments(current_student: StudentUser, db: DbSession) -> list[EnrolmentResponse]:
    sp = db.scalar(select(StudentProfile).where(StudentProfile.user_id == current_student.id))
    if sp is None:
        return []
    rows = list(db.scalars(select(Enrolment).where(Enrolment.student_id == sp.id)).all())
    return [EnrolmentResponse.model_validate(r) for r in rows]


@structure_router.get("/my-assignments", response_model=list[FacultyAssignmentResponse])
def list_my_faculty_assignments(
    current_faculty: ApprovedFacultyUser,
    db: DbSession,
) -> list[FacultyAssignmentResponse]:
    """Approved FACULTY only; pending-faculty STUDENT accounts receive 403 Forbidden."""
    fp = db.scalar(select(FacultyProfile).where(FacultyProfile.user_id == current_faculty.id))
    if fp is None:
        return []
    rows = list(db.scalars(select(FacultyAssignment).where(FacultyAssignment.faculty_id == fp.id)).all())
    return [FacultyAssignmentResponse.model_validate(r) for r in rows]
