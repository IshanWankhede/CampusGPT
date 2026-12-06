"""Unit tests for the centralized authorization policy package (P05, PD-07, PD-14)."""

from datetime import date, datetime, timezone
import uuid

from fastapi import HTTPException
import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import service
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
from app.models.user import AuthProvider, CollegeName, User, UserRole
from app.policies import (
    assert_institution_access,
    can_access_institution,
    can_read_class,
    has_designation,
    is_approved_faculty,
    is_faculty_assigned,
    is_student_enrolled_in_class,
    resolve_user_institution_id,
)


def _get_inst(db: Session, code: str) -> Institution:
    inst = db.scalar(select(Institution).where(Institution.code == code))
    assert inst is not None, f"Seeded institution {code} missing"
    return inst


def _make_user(
    db: Session,
    *,
    role: UserRole,
    college: CollegeName | None,
    inst: Institution | None,
) -> User:
    user = User(
        email=f"pol.{uuid.uuid4().hex[:8]}@{(college.value.lower() if college else 'campusgpt')}.edu",
        hashed_password=service.hash_password("TestPass123!"),
        full_name="Policy Test User",
        role=role,
        college=college,
        institution_id=inst.id if inst else None,
        auth_provider=AuthProvider.LOCAL,
        is_active=True,
        is_email_verified=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def test_institution_isolation_policy(db_session: Session):
    """PD-07: Scoped users only access their own institution; global admin accesses all."""
    coep = _get_inst(db_session, "COEP")
    pict = _get_inst(db_session, "PICT")

    student_coep = _make_user(db_session, role=UserRole.STUDENT, college=CollegeName.COEP, inst=coep)
    admin_global = _make_user(db_session, role=UserRole.ADMIN, college=None, inst=None)
    admin_pict = _make_user(db_session, role=UserRole.ADMIN, college=CollegeName.PICT, inst=pict)

    assert resolve_user_institution_id(db_session, student_coep) == coep.id
    assert can_access_institution(db_session, student_coep, coep.id) is True
    assert can_access_institution(db_session, student_coep, pict.id) is False

    with pytest.raises(HTTPException) as exc:
        assert_institution_access(db_session, student_coep, pict.id)
    assert exc.value.status_code == 403

    assert can_access_institution(db_session, admin_global, coep.id) is True
    assert can_access_institution(db_session, admin_global, pict.id) is True
    assert can_access_institution(db_session, admin_pict, pict.id) is True
    assert can_access_institution(db_session, admin_pict, coep.id) is False


def test_pending_faculty_is_not_approved_faculty(db_session: Session):
    """Pending-faculty STUDENT must fail is_approved_faculty policy check."""
    vit = _get_inst(db_session, "VIT")
    pending_user = _make_user(db_session, role=UserRole.STUDENT, college=CollegeName.VIT, inst=vit)
    db_session.add(
        RoleRequest(
            user_id=pending_user.id,
            applicant_email=pending_user.email,
            requested_role=UserRole.FACULTY,
            status=RoleRequestStatus.PENDING,
        )
    )
    db_session.commit()

    approved_faculty = _make_user(db_session, role=UserRole.FACULTY, college=CollegeName.VIT, inst=vit)
    assert is_approved_faculty(pending_user) is False
    assert is_approved_faculty(approved_faculty) is True


def test_scoped_designations_and_revocation(db_session: Session):
    """PD-14: Active scoped designations match only within their scope and stop after revocation."""
    coep = _get_inst(db_session, "COEP")
    faculty = _make_user(db_session, role=UserRole.FACULTY, college=CollegeName.COEP, inst=coep)
    student = _make_user(db_session, role=UserRole.STUDENT, college=CollegeName.COEP, inst=coep)

    dept_cs = Department(institution_id=coep.id, code="CS", name="Computer Science")
    dept_mech = Department(institution_id=coep.id, code="MECH", name="Mechanical")
    db_session.add_all([dept_cs, dept_mech])
    db_session.commit()

    hod_desig = db_session.scalar(select(Designation).where(Designation.code == "HOD"))
    assert hod_desig is not None

    grant = UserDesignation(
        institution_id=coep.id,
        user_id=faculty.id,
        designation_id=hod_desig.id,
        department_id=dept_cs.id,
    )
    db_session.add(grant)
    db_session.commit()

    assert has_designation(db_session, faculty, "HOD", department_id=dept_cs.id) is True
    assert has_designation(db_session, faculty, "HOD", department_id=dept_mech.id) is False
    assert has_designation(db_session, student, "HOD", department_id=dept_cs.id) is False

    # Revoke designation
    grant.revoked_at = datetime.now(timezone.utc)
    db_session.commit()
    assert has_designation(db_session, faculty, "HOD", department_id=dept_cs.id) is False


def test_enrolment_and_faculty_assignment_policies(db_session: Session):
    """Students only read enrolled classes; faculty only read assigned classes (or via Dean/Coord)."""
    coep = _get_inst(db_session, "COEP")
    dept = Department(institution_id=coep.id, code="CSE", name="CSE")
    db_session.add(dept)
    db_session.flush()
    prog = Program(institution_id=coep.id, department_id=dept.id, code="BTECH", name="B.Tech", duration_years=4)
    db_session.add(prog)
    db_session.flush()
    branch = Branch(
        institution_id=coep.id, department_id=dept.id, program_id=prog.id, code="COMP", name="Computer Engg"
    )
    ay = AcademicYear(
        institution_id=coep.id, label="2026-27", starts_on=date(2026, 7, 1), ends_on=date(2027, 5, 31), is_current=True
    )
    db_session.add_all([branch, ay])
    db_session.flush()
    sem = Semester(institution_id=coep.id, academic_year_id=ay.id, number=1, label="Sem 1", is_current=True)
    db_session.add(sem)
    db_session.flush()
    subj = Subject(institution_id=coep.id, branch_id=branch.id, semester_id=sem.id, code="CS101", name="DSA", credits=4)
    cls_a = AcademicClass(
        institution_id=coep.id, branch_id=branch.id, academic_year_id=ay.id, semester_id=sem.id, name="TY-A"
    )
    cls_b = AcademicClass(
        institution_id=coep.id, branch_id=branch.id, academic_year_id=ay.id, semester_id=sem.id, name="TY-B"
    )
    db_session.add_all([subj, cls_a, cls_b])
    db_session.commit()

    u_stu = _make_user(db_session, role=UserRole.STUDENT, college=CollegeName.COEP, inst=coep)
    u_fac = _make_user(db_session, role=UserRole.FACULTY, college=CollegeName.COEP, inst=coep)

    sp = StudentProfile(user_id=u_stu.id, institution_id=coep.id, department_id=dept.id, branch_id=branch.id)
    fp = FacultyProfile(user_id=u_fac.id, institution_id=coep.id, department_id=dept.id)
    db_session.add_all([sp, fp])
    db_session.flush()

    db_session.add(Enrolment(institution_id=coep.id, student_id=sp.id, class_id=cls_a.id, semester_id=sem.id))
    db_session.add(
        FacultyAssignment(
            institution_id=coep.id, faculty_id=fp.id, subject_id=subj.id, class_id=cls_a.id, semester_id=sem.id
        )
    )
    db_session.commit()

    assert is_student_enrolled_in_class(db_session, u_stu, cls_a.id) is True
    assert is_student_enrolled_in_class(db_session, u_stu, cls_b.id) is False
    assert is_faculty_assigned(db_session, u_fac, class_id=cls_a.id, subject_id=subj.id) is True
    assert is_faculty_assigned(db_session, u_fac, class_id=cls_b.id) is False

    assert can_read_class(db_session, u_stu, cls_a) is True
    assert can_read_class(db_session, u_stu, cls_b) is False
    assert can_read_class(db_session, u_fac, cls_a) is True
    assert can_read_class(db_session, u_fac, cls_b) is False
