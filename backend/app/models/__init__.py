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
from app.models.audit_log import AuditLog
from app.models.auth_attempt import AuthAttempt
from app.models.designation import Designation, DesignationScope, UserDesignation
from app.models.login_code import LoginCode
from app.models.otp_verification import OtpPurpose, OtpVerification
from app.models.refresh_token import RefreshToken
from app.models.role_request import RoleRequest, RoleRequestStatus
from app.models.user import AuthProvider, CollegeName, User, UserRole

__all__ = [
    "AcademicClass",
    "AcademicYear",
    "AuditLog",
    "AuthAttempt",
    "AuthProvider",
    "Branch",
    "CollegeName",
    "Department",
    "Designation",
    "DesignationScope",
    "Enrolment",
    "FacultyAssignment",
    "FacultyProfile",
    "Institution",
    "LoginCode",
    "OtpPurpose",
    "OtpVerification",
    "Program",
    "RefreshToken",
    "RoleRequest",
    "RoleRequestStatus",
    "Semester",
    "StudentProfile",
    "Subject",
    "User",
    "UserDesignation",
    "UserRole",
]
