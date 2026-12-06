"""Create academic structure, institution isolation, and designation tables (P05).

Revision ID: 0013
Revises: 0012
Create Date: 2026-12-06
"""

import uuid

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0013"
down_revision = "0012"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()

    # 1. Institutions (PD-07 Option B)
    op.create_table(
        "institutions",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("code", sa.String(length=32), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("code", name="uq_institutions_code"),
    )
    op.create_index("ix_institutions_code", "institutions", ["code"])

    # Seed reference institutions matching CollegeName enum
    institutions_table = sa.table(
        "institutions",
        sa.column("id", sa.Uuid()),
        sa.column("code", sa.String()),
        sa.column("name", sa.String()),
        sa.column("is_active", sa.Boolean()),
    )
    op.bulk_insert(
        institutions_table,
        [
            {"id": uuid.uuid4(), "code": "COEP", "name": "COEP Technological University", "is_active": True},
            {"id": uuid.uuid4(), "code": "PICT", "name": "Pune Institute of Computer Technology", "is_active": True},
            {"id": uuid.uuid4(), "code": "VIT", "name": "Vishwakarma Institute of Technology", "is_active": True},
        ],
    )

    # 2. Optional additive institution_id on users, backfilled from users.college
    op.add_column(
        "users",
        sa.Column(
            "institution_id",
            sa.Uuid(),
            sa.ForeignKey("institutions.id", ondelete="SET NULL"),
            nullable=True,
        ),
    )
    op.create_index("ix_users_institution_id", "users", ["institution_id"])

    if bind.dialect.name == "postgresql":
        op.execute(
            """
            UPDATE users u
            SET institution_id = i.id
            FROM institutions i
            WHERE u.college IS NOT NULL
              AND u.college::text = i.code
              AND u.institution_id IS NULL
            """
        )

    # 3. Departments
    op.create_table(
        "departments",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("institution_id", sa.Uuid(), sa.ForeignKey("institutions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("code", sa.String(length=32), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("institution_id", "code", name="uq_departments_institution_code"),
    )
    op.create_index("ix_departments_institution_id", "departments", ["institution_id"])

    # 4. Programs
    op.create_table(
        "programs",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("institution_id", sa.Uuid(), sa.ForeignKey("institutions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("department_id", sa.Uuid(), sa.ForeignKey("departments.id", ondelete="CASCADE"), nullable=False),
        sa.Column("code", sa.String(length=32), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("duration_years", sa.Integer(), nullable=False, server_default="4"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("institution_id", "code", name="uq_programs_institution_code"),
    )
    op.create_index("ix_programs_institution_id", "programs", ["institution_id"])
    op.create_index("ix_programs_department_id", "programs", ["department_id"])

    # 5. Branches
    op.create_table(
        "branches",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("institution_id", sa.Uuid(), sa.ForeignKey("institutions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("department_id", sa.Uuid(), sa.ForeignKey("departments.id", ondelete="CASCADE"), nullable=False),
        sa.Column("program_id", sa.Uuid(), sa.ForeignKey("programs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("code", sa.String(length=32), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("institution_id", "code", name="uq_branches_institution_code"),
    )
    op.create_index("ix_branches_institution_id", "branches", ["institution_id"])
    op.create_index("ix_branches_department_id", "branches", ["department_id"])
    op.create_index("ix_branches_program_id", "branches", ["program_id"])

    # 6. Academic years
    op.create_table(
        "academic_years",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("institution_id", sa.Uuid(), sa.ForeignKey("institutions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("label", sa.String(length=32), nullable=False),
        sa.Column("starts_on", sa.Date(), nullable=False),
        sa.Column("ends_on", sa.Date(), nullable=False),
        sa.Column("is_current", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("institution_id", "label", name="uq_academic_years_institution_label"),
    )
    op.create_index("ix_academic_years_institution_id", "academic_years", ["institution_id"])

    # 7. Semesters
    op.create_table(
        "semesters",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("institution_id", sa.Uuid(), sa.ForeignKey("institutions.id", ondelete="CASCADE"), nullable=False),
        sa.Column(
            "academic_year_id", sa.Uuid(), sa.ForeignKey("academic_years.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("number", sa.Integer(), nullable=False),
        sa.Column("label", sa.String(length=64), nullable=False),
        sa.Column("starts_on", sa.Date(), nullable=True),
        sa.Column("ends_on", sa.Date(), nullable=True),
        sa.Column("is_current", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("institution_id", "academic_year_id", "number", name="uq_semesters_inst_year_num"),
    )
    op.create_index("ix_semesters_institution_id", "semesters", ["institution_id"])
    op.create_index("ix_semesters_academic_year_id", "semesters", ["academic_year_id"])

    # 8. Subjects
    op.create_table(
        "subjects",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("institution_id", sa.Uuid(), sa.ForeignKey("institutions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("branch_id", sa.Uuid(), sa.ForeignKey("branches.id", ondelete="CASCADE"), nullable=False),
        sa.Column("semester_id", sa.Uuid(), sa.ForeignKey("semesters.id", ondelete="CASCADE"), nullable=False),
        sa.Column("code", sa.String(length=32), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("credits", sa.Integer(), nullable=False, server_default="3"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("institution_id", "branch_id", "semester_id", "code", name="uq_subjects_scope_code"),
    )
    op.create_index("ix_subjects_institution_id", "subjects", ["institution_id"])
    op.create_index("ix_subjects_branch_id", "subjects", ["branch_id"])
    op.create_index("ix_subjects_semester_id", "subjects", ["semester_id"])

    # 9. Classes
    op.create_table(
        "classes",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("institution_id", sa.Uuid(), sa.ForeignKey("institutions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("branch_id", sa.Uuid(), sa.ForeignKey("branches.id", ondelete="CASCADE"), nullable=False),
        sa.Column(
            "academic_year_id", sa.Uuid(), sa.ForeignKey("academic_years.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("semester_id", sa.Uuid(), sa.ForeignKey("semesters.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(length=64), nullable=False),
        sa.Column("section", sa.String(length=16), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("institution_id", "branch_id", "semester_id", "name", name="uq_classes_scope_name"),
    )
    op.create_index("ix_classes_institution_id", "classes", ["institution_id"])
    op.create_index("ix_classes_branch_id", "classes", ["branch_id"])
    op.create_index("ix_classes_academic_year_id", "classes", ["academic_year_id"])
    op.create_index("ix_classes_semester_id", "classes", ["semester_id"])

    # 10. Student profiles
    op.create_table(
        "student_profiles",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("institution_id", sa.Uuid(), sa.ForeignKey("institutions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("department_id", sa.Uuid(), sa.ForeignKey("departments.id", ondelete="SET NULL"), nullable=True),
        sa.Column("program_id", sa.Uuid(), sa.ForeignKey("programs.id", ondelete="SET NULL"), nullable=True),
        sa.Column("branch_id", sa.Uuid(), sa.ForeignKey("branches.id", ondelete="SET NULL"), nullable=True),
        sa.Column(
            "academic_year_id", sa.Uuid(), sa.ForeignKey("academic_years.id", ondelete="SET NULL"), nullable=True
        ),
        sa.Column("semester_id", sa.Uuid(), sa.ForeignKey("semesters.id", ondelete="SET NULL"), nullable=True),
        sa.Column("roll_no", sa.String(length=64), nullable=True),
        sa.Column("prn", sa.String(length=64), nullable=True),
        sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("user_id", name="uq_student_profiles_user_id"),
    )
    op.create_index("ix_student_profiles_user_id", "student_profiles", ["user_id"])
    op.create_index("ix_student_profiles_institution_id", "student_profiles", ["institution_id"])
    op.create_index("ix_student_profiles_roll_no", "student_profiles", ["roll_no"])
    op.create_index("ix_student_profiles_prn", "student_profiles", ["prn"])

    # 11. Faculty profiles
    op.create_table(
        "faculty_profiles",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("institution_id", sa.Uuid(), sa.ForeignKey("institutions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("department_id", sa.Uuid(), sa.ForeignKey("departments.id", ondelete="SET NULL"), nullable=True),
        sa.Column("employee_code", sa.String(length=64), nullable=True),
        sa.Column("title", sa.String(length=128), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("user_id", name="uq_faculty_profiles_user_id"),
    )
    op.create_index("ix_faculty_profiles_user_id", "faculty_profiles", ["user_id"])
    op.create_index("ix_faculty_profiles_institution_id", "faculty_profiles", ["institution_id"])
    op.create_index("ix_faculty_profiles_employee_code", "faculty_profiles", ["employee_code"])

    # 12. Enrolments
    op.create_table(
        "enrolments",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("institution_id", sa.Uuid(), sa.ForeignKey("institutions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("student_id", sa.Uuid(), sa.ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False),
        sa.Column("class_id", sa.Uuid(), sa.ForeignKey("classes.id", ondelete="CASCADE"), nullable=False),
        sa.Column("semester_id", sa.Uuid(), sa.ForeignKey("semesters.id", ondelete="CASCADE"), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="ACTIVE"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("student_id", "class_id", "semester_id", name="uq_enrolments_student_class_sem"),
    )
    op.create_index("ix_enrolments_institution_id", "enrolments", ["institution_id"])
    op.create_index("ix_enrolments_student_id", "enrolments", ["student_id"])
    op.create_index("ix_enrolments_class_id", "enrolments", ["class_id"])
    op.create_index("ix_enrolments_semester_id", "enrolments", ["semester_id"])

    # 13. Faculty assignments
    op.create_table(
        "faculty_assignments",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("institution_id", sa.Uuid(), sa.ForeignKey("institutions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("faculty_id", sa.Uuid(), sa.ForeignKey("faculty_profiles.id", ondelete="CASCADE"), nullable=False),
        sa.Column("subject_id", sa.Uuid(), sa.ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("class_id", sa.Uuid(), sa.ForeignKey("classes.id", ondelete="CASCADE"), nullable=False),
        sa.Column("semester_id", sa.Uuid(), sa.ForeignKey("semesters.id", ondelete="CASCADE"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint(
            "faculty_id",
            "subject_id",
            "class_id",
            "semester_id",
            name="uq_faculty_assignments_scope",
        ),
    )
    op.create_index("ix_faculty_assignments_institution_id", "faculty_assignments", ["institution_id"])
    op.create_index("ix_faculty_assignments_faculty_id", "faculty_assignments", ["faculty_id"])
    op.create_index("ix_faculty_assignments_subject_id", "faculty_assignments", ["subject_id"])
    op.create_index("ix_faculty_assignments_class_id", "faculty_assignments", ["class_id"])
    op.create_index("ix_faculty_assignments_semester_id", "faculty_assignments", ["semester_id"])

    # 14. Designations & User Designations (PD-14)
    if bind.dialect.name == "postgresql":
        scope_enum = postgresql.ENUM(
            "INSTITUTION",
            "DEPARTMENT",
            "CLASS",
            "FUNCTION",
            name="designation_scope",
            create_type=False,
        )
        scope_enum.create(bind, checkfirst=True)
    else:
        scope_enum = sa.Enum("INSTITUTION", "DEPARTMENT", "CLASS", "FUNCTION", name="designation_scope")

    op.create_table(
        "designations",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("code", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=128), nullable=False),
        sa.Column("scope_type", scope_enum, nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("code", name="uq_designations_code"),
    )
    op.create_index("ix_designations_code", "designations", ["code"])

    designations_table = sa.table(
        "designations",
        sa.column("id", sa.Uuid()),
        sa.column("code", sa.String()),
        sa.column("name", sa.String()),
        sa.column("scope_type", sa.String()),
        sa.column("description", sa.Text()),
    )
    op.bulk_insert(
        designations_table,
        [
            {
                "id": uuid.uuid4(),
                "code": "HOD",
                "name": "Head of Department",
                "scope_type": "DEPARTMENT",
                "description": "Department-scoped oversight for notices and analytics.",
            },
            {
                "id": uuid.uuid4(),
                "code": "DEAN",
                "name": "Dean",
                "scope_type": "INSTITUTION",
                "description": "Institution-wide academic oversight.",
            },
            {
                "id": uuid.uuid4(),
                "code": "CLASS_COORDINATOR",
                "name": "Class Coordinator",
                "scope_type": "CLASS",
                "description": "Class-scoped coordination.",
            },
            {
                "id": uuid.uuid4(),
                "code": "PLACEMENT_COORDINATOR",
                "name": "Placement Coordinator",
                "scope_type": "FUNCTION",
                "description": "Function-scoped career and placement management.",
            },
            {
                "id": uuid.uuid4(),
                "code": "OPPORTUNITIES_COORDINATOR",
                "name": "Opportunities Coordinator",
                "scope_type": "FUNCTION",
                "description": "Function-scoped internship and hackathon approvals.",
            },
        ],
    )

    op.create_table(
        "user_designations",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("institution_id", sa.Uuid(), sa.ForeignKey("institutions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("designation_id", sa.Uuid(), sa.ForeignKey("designations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("department_id", sa.Uuid(), sa.ForeignKey("departments.id", ondelete="SET NULL"), nullable=True),
        sa.Column("class_id", sa.Uuid(), sa.ForeignKey("classes.id", ondelete="SET NULL"), nullable=True),
        sa.Column("scope_label", sa.String(length=64), nullable=True),
        sa.Column("granted_by", sa.Uuid(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("granted_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_user_designations_institution_id", "user_designations", ["institution_id"])
    op.create_index("ix_user_designations_user_id", "user_designations", ["user_id"])
    op.create_index("ix_user_designations_designation_id", "user_designations", ["designation_id"])
    op.create_index("ix_user_designations_department_id", "user_designations", ["department_id"])
    op.create_index("ix_user_designations_class_id", "user_designations", ["class_id"])


def downgrade() -> None:
    op.drop_index("ix_user_designations_class_id", table_name="user_designations")
    op.drop_index("ix_user_designations_department_id", table_name="user_designations")
    op.drop_index("ix_user_designations_designation_id", table_name="user_designations")
    op.drop_index("ix_user_designations_user_id", table_name="user_designations")
    op.drop_index("ix_user_designations_institution_id", table_name="user_designations")
    op.drop_table("user_designations")

    op.drop_index("ix_designations_code", table_name="designations")
    op.drop_table("designations")
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        sa.Enum(name="designation_scope").drop(bind, checkfirst=True)

    op.drop_index("ix_faculty_assignments_semester_id", table_name="faculty_assignments")
    op.drop_index("ix_faculty_assignments_class_id", table_name="faculty_assignments")
    op.drop_index("ix_faculty_assignments_subject_id", table_name="faculty_assignments")
    op.drop_index("ix_faculty_assignments_faculty_id", table_name="faculty_assignments")
    op.drop_index("ix_faculty_assignments_institution_id", table_name="faculty_assignments")
    op.drop_table("faculty_assignments")

    op.drop_index("ix_enrolments_semester_id", table_name="enrolments")
    op.drop_index("ix_enrolments_class_id", table_name="enrolments")
    op.drop_index("ix_enrolments_student_id", table_name="enrolments")
    op.drop_index("ix_enrolments_institution_id", table_name="enrolments")
    op.drop_table("enrolments")

    op.drop_index("ix_faculty_profiles_employee_code", table_name="faculty_profiles")
    op.drop_index("ix_faculty_profiles_institution_id", table_name="faculty_profiles")
    op.drop_index("ix_faculty_profiles_user_id", table_name="faculty_profiles")
    op.drop_table("faculty_profiles")

    op.drop_index("ix_student_profiles_prn", table_name="student_profiles")
    op.drop_index("ix_student_profiles_roll_no", table_name="student_profiles")
    op.drop_index("ix_student_profiles_institution_id", table_name="student_profiles")
    op.drop_index("ix_student_profiles_user_id", table_name="student_profiles")
    op.drop_table("student_profiles")

    op.drop_index("ix_classes_semester_id", table_name="classes")
    op.drop_index("ix_classes_academic_year_id", table_name="classes")
    op.drop_index("ix_classes_branch_id", table_name="classes")
    op.drop_index("ix_classes_institution_id", table_name="classes")
    op.drop_table("classes")

    op.drop_index("ix_subjects_semester_id", table_name="subjects")
    op.drop_index("ix_subjects_branch_id", table_name="subjects")
    op.drop_index("ix_subjects_institution_id", table_name="subjects")
    op.drop_table("subjects")

    op.drop_index("ix_semesters_academic_year_id", table_name="semesters")
    op.drop_index("ix_semesters_institution_id", table_name="semesters")
    op.drop_table("semesters")

    op.drop_index("ix_academic_years_institution_id", table_name="academic_years")
    op.drop_table("academic_years")

    op.drop_index("ix_branches_program_id", table_name="branches")
    op.drop_index("ix_branches_department_id", table_name="branches")
    op.drop_index("ix_branches_institution_id", table_name="branches")
    op.drop_table("branches")

    op.drop_index("ix_programs_department_id", table_name="programs")
    op.drop_index("ix_programs_institution_id", table_name="programs")
    op.drop_table("programs")

    op.drop_index("ix_departments_institution_id", table_name="departments")
    op.drop_table("departments")

    op.drop_index("ix_users_institution_id", table_name="users")
    op.drop_column("users", "institution_id")

    op.drop_index("ix_institutions_code", table_name="institutions")
    op.drop_table("institutions")
