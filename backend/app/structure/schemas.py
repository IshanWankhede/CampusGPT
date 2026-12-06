from datetime import date, datetime
import uuid

from pydantic import BaseModel, ConfigDict, Field

from app.models.designation import DesignationScope
from app.models.user import UserRole


class InstitutionCreate(BaseModel):
    code: str = Field(min_length=2, max_length=32)
    name: str = Field(min_length=2, max_length=255)


class InstitutionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    code: str
    name: str
    is_active: bool
    created_at: datetime


class DepartmentCreate(BaseModel):
    institution_id: uuid.UUID | None = None
    code: str = Field(min_length=1, max_length=32)
    name: str = Field(min_length=2, max_length=255)


class DepartmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    institution_id: uuid.UUID
    code: str
    name: str
    created_at: datetime


class ProgramCreate(BaseModel):
    institution_id: uuid.UUID | None = None
    department_id: uuid.UUID
    code: str = Field(min_length=1, max_length=32)
    name: str = Field(min_length=2, max_length=255)
    duration_years: int = Field(default=4, ge=1, le=8)


class ProgramResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    institution_id: uuid.UUID
    department_id: uuid.UUID
    code: str
    name: str
    duration_years: int
    created_at: datetime


class BranchCreate(BaseModel):
    institution_id: uuid.UUID | None = None
    department_id: uuid.UUID
    program_id: uuid.UUID
    code: str = Field(min_length=1, max_length=32)
    name: str = Field(min_length=2, max_length=255)


class BranchResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    institution_id: uuid.UUID
    department_id: uuid.UUID
    program_id: uuid.UUID
    code: str
    name: str
    created_at: datetime


class AcademicYearCreate(BaseModel):
    institution_id: uuid.UUID | None = None
    label: str = Field(min_length=2, max_length=32)
    starts_on: date
    ends_on: date
    is_current: bool = False


class AcademicYearResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    institution_id: uuid.UUID
    label: str
    starts_on: date
    ends_on: date
    is_current: bool
    created_at: datetime


class SemesterCreate(BaseModel):
    institution_id: uuid.UUID | None = None
    academic_year_id: uuid.UUID
    number: int = Field(ge=1, le=16)
    label: str = Field(min_length=2, max_length=64)
    starts_on: date | None = None
    ends_on: date | None = None
    is_current: bool = False


class SemesterResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    institution_id: uuid.UUID
    academic_year_id: uuid.UUID
    number: int
    label: str
    starts_on: date | None = None
    ends_on: date | None = None
    is_current: bool
    created_at: datetime


class SubjectCreate(BaseModel):
    institution_id: uuid.UUID | None = None
    branch_id: uuid.UUID
    semester_id: uuid.UUID
    code: str = Field(min_length=1, max_length=32)
    name: str = Field(min_length=2, max_length=255)
    credits: int = Field(default=3, ge=0, le=20)


class SubjectResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    institution_id: uuid.UUID
    branch_id: uuid.UUID
    semester_id: uuid.UUID
    code: str
    name: str
    credits: int
    created_at: datetime


class AcademicClassCreate(BaseModel):
    institution_id: uuid.UUID | None = None
    branch_id: uuid.UUID
    academic_year_id: uuid.UUID
    semester_id: uuid.UUID
    name: str = Field(min_length=1, max_length=64)
    section: str | None = Field(default=None, max_length=16)


class AcademicClassResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    institution_id: uuid.UUID
    branch_id: uuid.UUID
    academic_year_id: uuid.UUID
    semester_id: uuid.UUID
    name: str
    section: str | None = None
    created_at: datetime


class StudentProfileCreate(BaseModel):
    user_id: uuid.UUID
    institution_id: uuid.UUID | None = None
    department_id: uuid.UUID | None = None
    program_id: uuid.UUID | None = None
    branch_id: uuid.UUID | None = None
    academic_year_id: uuid.UUID | None = None
    semester_id: uuid.UUID | None = None
    roll_no: str | None = Field(default=None, max_length=64)
    prn: str | None = Field(default=None, max_length=64)


class StudentProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    institution_id: uuid.UUID
    department_id: uuid.UUID | None = None
    program_id: uuid.UUID | None = None
    branch_id: uuid.UUID | None = None
    academic_year_id: uuid.UUID | None = None
    semester_id: uuid.UUID | None = None
    roll_no: str | None = None
    prn: str | None = None
    verified_at: datetime | None = None
    created_at: datetime


class FacultyProfileCreate(BaseModel):
    user_id: uuid.UUID
    institution_id: uuid.UUID | None = None
    department_id: uuid.UUID | None = None
    employee_code: str | None = Field(default=None, max_length=64)
    title: str | None = Field(default=None, max_length=128)


class FacultyProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    institution_id: uuid.UUID
    department_id: uuid.UUID | None = None
    employee_code: str | None = None
    title: str | None = None
    created_at: datetime


class EnrolmentCreate(BaseModel):
    institution_id: uuid.UUID | None = None
    student_id: uuid.UUID
    class_id: uuid.UUID
    semester_id: uuid.UUID
    status: str = Field(default="ACTIVE", max_length=32)


class EnrolmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    institution_id: uuid.UUID
    student_id: uuid.UUID
    class_id: uuid.UUID
    semester_id: uuid.UUID
    status: str
    created_at: datetime


class FacultyAssignmentCreate(BaseModel):
    institution_id: uuid.UUID | None = None
    faculty_id: uuid.UUID
    subject_id: uuid.UUID
    class_id: uuid.UUID
    semester_id: uuid.UUID


class FacultyAssignmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    institution_id: uuid.UUID
    faculty_id: uuid.UUID
    subject_id: uuid.UUID
    class_id: uuid.UUID
    semester_id: uuid.UUID
    created_at: datetime


class DesignationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    code: str
    name: str
    scope_type: DesignationScope
    description: str | None = None
    created_at: datetime


class UserDesignationGrant(BaseModel):
    institution_id: uuid.UUID | None = None
    user_id: uuid.UUID
    designation_code: str = Field(min_length=2, max_length=64)
    department_id: uuid.UUID | None = None
    class_id: uuid.UUID | None = None
    scope_label: str | None = Field(default=None, max_length=64)


class UserDesignationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    institution_id: uuid.UUID
    user_id: uuid.UUID
    designation_id: uuid.UUID
    department_id: uuid.UUID | None = None
    class_id: uuid.UUID | None = None
    scope_label: str | None = None
    granted_by: uuid.UUID | None = None
    granted_at: datetime
    revoked_at: datetime | None = None


class ActiveDesignationSummary(BaseModel):
    code: str
    name: str
    scope_type: DesignationScope
    department_id: uuid.UUID | None = None
    class_id: uuid.UUID | None = None
    scope_label: str | None = None


class AdminStructureCounts(BaseModel):
    departments_count: int = 0
    programs_count: int = 0
    branches_count: int = 0
    classes_count: int = 0
    subjects_count: int = 0
    pending_role_requests_count: int = 0


class DashboardSummaryResponse(BaseModel):
    role: UserRole
    is_pending_faculty: bool
    institution: InstitutionResponse | None = None
    active_designations: list[ActiveDesignationSummary] = []
    student_profile: StudentProfileResponse | None = None
    faculty_profile: FacultyProfileResponse | None = None
    enrolments_count: int = 0
    faculty_assignments_count: int = 0
    admin_counts: AdminStructureCounts | None = None
