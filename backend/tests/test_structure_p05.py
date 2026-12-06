"""HTTP integration, RBAC matrix, and institution isolation tests for P05 structure APIs."""

import uuid
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.auth import service
from app.models.audit_log import AuditLog
from app.models.academic import Institution
from app.models.role_request import RoleRequest, RoleRequestStatus
from app.models.user import AuthProvider, CollegeName, User, UserRole


def _get_inst(db: Session, code: str) -> Institution:
    inst = db.scalar(select(Institution).where(Institution.code == code))
    assert inst is not None
    return inst


def _make_user_and_token(
    db: Session, *, role: UserRole, college: CollegeName | None
) -> tuple[User, str]:
    inst = _get_inst(db, college.value) if college else None
    user = User(
        email=f"p05.{uuid.uuid4().hex[:8]}@{(college.value.lower() if college else 'campusgpt')}.edu",
        hashed_password=service.hash_password("TestPass123!"),
        full_name="P05 Test User",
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
    return user, service.create_access_token(user)


def test_role_route_matrix_401_and_403(client: TestClient, db_session: Session):
    """Unauthenticated gets 401; STUDENT/pending-FACULTY/FACULTY get 403 on admin endpoints."""
    # Unauthenticated
    assert client.get("/api/v1/structure/dashboard-summary").status_code == 401
    assert client.post("/api/v1/admin/departments", json={"code": "CS", "name": "CS"}).status_code == 401
    assert client.get("/api/v1/structure/my-assignments").status_code == 401

    coep = _get_inst(db_session, "COEP")
    _, student_tok = _make_user_and_token(db_session, role=UserRole.STUDENT, college=CollegeName.COEP)
    pending_user, pending_tok = _make_user_and_token(db_session, role=UserRole.STUDENT, college=CollegeName.COEP)
    db_session.add(
        RoleRequest(
            user_id=pending_user.id,
            applicant_email=pending_user.email,
            requested_role=UserRole.FACULTY,
            status=RoleRequestStatus.PENDING,
        )
    )
    db_session.commit()
    _, faculty_tok = _make_user_and_token(db_session, role=UserRole.FACULTY, college=CollegeName.COEP)
    _, admin_tok = _make_user_and_token(db_session, role=UserRole.ADMIN, college=None)

    # Admin write routes forbidden for non-admins
    for tok in (student_tok, pending_tok, faculty_tok):
        headers = {"Authorization": f"Bearer {tok}"}
        res = client.post(
            "/api/v1/admin/departments",
            headers=headers,
            json={"institution_id": str(coep.id), "code": "CS", "name": "Computer Science"},
        )
        assert res.status_code == 403

    # Approved-faculty endpoint rejects STUDENT, pending-faculty STUDENT, and ADMIN
    for tok in (student_tok, pending_tok, admin_tok):
        res = client.get("/api/v1/structure/my-assignments", headers={"Authorization": f"Bearer {tok}"})
        assert res.status_code == 403

    # Pending-faculty dashboard summary clearly identifies pending state and exposes zero faculty load
    pending_summary = client.get(
        "/api/v1/structure/dashboard-summary",
        headers={"Authorization": f"Bearer {pending_tok}"},
    )
    assert pending_summary.status_code == 200
    assert pending_summary.json()["is_pending_faculty"] is True
    assert pending_summary.json()["faculty_profile"] is None

    # Approved faculty succeeds on my-assignments (empty list initially)
    fac_res = client.get("/api/v1/structure/my-assignments", headers={"Authorization": f"Bearer {faculty_tok}"})
    assert fac_res.status_code == 200
    assert fac_res.json() == []


def test_admin_structure_lifecycle_and_audit_and_scoping(client: TestClient, db_session: Session):
    """End-to-end academic hierarchy creation, audit logging, enrolment scoping, and cross-institution isolation."""
    coep = _get_inst(db_session, "COEP")
    pict = _get_inst(db_session, "PICT")

    _, admin_tok = _make_user_and_token(db_session, role=UserRole.ADMIN, college=None)
    admin_hdr = {"Authorization": f"Bearer {admin_tok}"}

    student_coep, stu_coep_tok = _make_user_and_token(db_session, role=UserRole.STUDENT, college=CollegeName.COEP)
    other_coep, other_coep_tok = _make_user_and_token(db_session, role=UserRole.STUDENT, college=CollegeName.COEP)
    faculty_coep, fac_coep_tok = _make_user_and_token(db_session, role=UserRole.FACULTY, college=CollegeName.COEP)
    _, stu_pict_tok = _make_user_and_token(db_session, role=UserRole.STUDENT, college=CollegeName.PICT)

    # 1. Admin creates COEP structure hierarchy
    dept = client.post(
        "/api/v1/admin/departments",
        headers=admin_hdr,
        json={"institution_id": str(coep.id), "code": "CS", "name": "Computer Science"},
    )
    assert dept.status_code == 201
    dept_id = dept.json()["id"]

    # Duplicate department -> 409 Conflict
    dup = client.post(
        "/api/v1/admin/departments",
        headers=admin_hdr,
        json={"institution_id": str(coep.id), "code": "CS", "name": "Duplicate"},
    )
    assert dup.status_code == 409

    prog = client.post(
        "/api/v1/admin/programs",
        headers=admin_hdr,
        json={"institution_id": str(coep.id), "department_id": dept_id, "code": "BTECH", "name": "B.Tech"},
    )
    assert prog.status_code == 201
    prog_id = prog.json()["id"]

    branch = client.post(
        "/api/v1/admin/branches",
        headers=admin_hdr,
        json={
            "institution_id": str(coep.id),
            "department_id": dept_id,
            "program_id": prog_id,
            "code": "COMP",
            "name": "Computer Engineering",
        },
    )
    assert branch.status_code == 201
    branch_id = branch.json()["id"]

    ay = client.post(
        "/api/v1/admin/academic-years",
        headers=admin_hdr,
        json={
            "institution_id": str(coep.id),
            "label": "2026-27",
            "starts_on": "2026-07-01",
            "ends_on": "2027-05-31",
            "is_current": True,
        },
    )
    assert ay.status_code == 201
    ay_id = ay.json()["id"]

    sem = client.post(
        "/api/v1/admin/semesters",
        headers=admin_hdr,
        json={"institution_id": str(coep.id), "academic_year_id": ay_id, "number": 1, "label": "Sem 1"},
    )
    assert sem.status_code == 201
    sem_id = sem.json()["id"]

    subj = client.post(
        "/api/v1/admin/subjects",
        headers=admin_hdr,
        json={"institution_id": str(coep.id), "branch_id": branch_id, "semester_id": sem_id, "code": "CS101", "name": "DSA"},
    )
    assert subj.status_code == 201
    subj_id = subj.json()["id"]

    cls = client.post(
        "/api/v1/admin/classes",
        headers=admin_hdr,
        json={
            "institution_id": str(coep.id),
            "branch_id": branch_id,
            "academic_year_id": ay_id,
            "semester_id": sem_id,
            "name": "TY-COMP-A",
        },
    )
    assert cls.status_code == 201
    cls_id = cls.json()["id"]

    sp = client.post(
        "/api/v1/admin/student-profiles",
        headers=admin_hdr,
        json={"institution_id": str(coep.id), "user_id": str(student_coep.id), "roll_no": "COEP-01"},
    )
    assert sp.status_code == 201
    sp_id = sp.json()["id"]

    fp = client.post(
        "/api/v1/admin/faculty-profiles",
        headers=admin_hdr,
        json={"institution_id": str(coep.id), "user_id": str(faculty_coep.id), "department_id": dept_id},
    )
    assert fp.status_code == 201
    fp_id = fp.json()["id"]

    enrol = client.post(
        "/api/v1/admin/enrolments",
        headers=admin_hdr,
        json={"institution_id": str(coep.id), "student_id": sp_id, "class_id": cls_id, "semester_id": sem_id},
    )
    assert enrol.status_code == 201

    assign = client.post(
        "/api/v1/admin/faculty-assignments",
        headers=admin_hdr,
        json={
            "institution_id": str(coep.id),
            "faculty_id": fp_id,
            "subject_id": subj_id,
            "class_id": cls_id,
            "semester_id": sem_id,
        },
    )
    assert assign.status_code == 201

    grant = client.post(
        "/api/v1/admin/user-designations",
        headers=admin_hdr,
        json={
            "institution_id": str(coep.id),
            "user_id": str(faculty_coep.id),
            "designation_code": "HOD",
            "department_id": dept_id,
        },
    )
    assert grant.status_code == 201
    grant_id = grant.json()["id"]

    # 2. Verify audit trail recorded every mutation
    audit_count = db_session.scalar(
        select(func.count(AuditLog.id)).where(AuditLog.action.like("STRUCTURE_%") | AuditLog.action.like("DESIGNATION_%"))
    )
    assert audit_count >= 12

    # 3. Verify role-scoped reads & PD-07 institution isolation
    assert client.get(f"/api/v1/structure/classes/{cls_id}", headers={"Authorization": f"Bearer {stu_coep_tok}"}).status_code == 200
    assert client.get(f"/api/v1/structure/classes/{cls_id}", headers={"Authorization": f"Bearer {fac_coep_tok}"}).status_code == 200
    # Same-institution student NOT enrolled gets 403
    assert client.get(f"/api/v1/structure/classes/{cls_id}", headers={"Authorization": f"Bearer {other_coep_tok}"}).status_code == 403
    # Cross-institution student gets 403 on class AND cannot list COEP departments
    assert client.get(f"/api/v1/structure/classes/{cls_id}", headers={"Authorization": f"Bearer {stu_pict_tok}"}).status_code == 403
    pict_depts = client.get("/api/v1/structure/departments", headers={"Authorization": f"Bearer {stu_pict_tok}"})
    assert pict_depts.status_code == 200
    assert pict_depts.json() == []
    cross_query = client.get(
        f"/api/v1/structure/departments?institution_id={coep.id}",
        headers={"Authorization": f"Bearer {stu_pict_tok}"},
    )
    assert cross_query.status_code == 403

    # 4. Dashboard summary includes active designation and counts, then reflects revocation
    fac_summary = client.get("/api/v1/structure/dashboard-summary", headers={"Authorization": f"Bearer {fac_coep_tok}"})
    assert fac_summary.status_code == 200
    assert fac_summary.json()["faculty_assignments_count"] == 1
    assert [d["code"] for d in fac_summary.json()["active_designations"]] == ["HOD"]

    rev = client.post(f"/api/v1/admin/user-designations/{grant_id}/revoke", headers=admin_hdr)
    assert rev.status_code == 200
    fac_summary_after = client.get(
        "/api/v1/structure/dashboard-summary", headers={"Authorization": f"Bearer {fac_coep_tok}"}
    )
    assert fac_summary_after.json()["active_designations"] == []

    # 5. Scoped PICT admin cannot mutate COEP structure
    _, admin_pict_tok = _make_user_and_token(db_session, role=UserRole.ADMIN, college=CollegeName.PICT)
    cross_mut = client.post(
        "/api/v1/admin/departments",
        headers={"Authorization": f"Bearer {admin_pict_tok}"},
        json={"institution_id": str(coep.id), "code": "HACK", "name": "Cross Tenant"},
    )
    assert cross_mut.status_code == 403
    assert pict.id is not None
