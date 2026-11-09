# UI Prototype Integration & Mapping Report (P03)

**Audit Phase:** P03 — UI Reference Audit  
**Execution Context:** Strictly Read-Only Inspection  
**Date:** 2026-11-09  
**Output Document:** `docs/architecture/ui-mapping.md`  

---

## 1. Executive Summary

This report completes **Phase P03 (UI Reference Audit)** in accordance with `CampusGPT_Documentation/docs/35_UI_Prototype_Integration_and_Mapping.md` and `docs/prompts/phases/P03_UI_reference_audit.md`.

The Google AI Studio visual prototype (located in `ui-prototype/`) was inspected alongside the existing production React frontend (`frontend/src/`). The prototype represents a reference design containing rich mock UI screens across Student, Faculty, and Admin personas, dark canvas containers, Lucide icons, and interactive widgets. 

As mandated by project constraints:
- The prototype is **read-only reference material**. It is **never** copied directly over `frontend/`.
- Prototype mock data (`ui-prototype/src/data/`) remains isolated in Data Environment A.
- Prototype TypeScript code (`.tsx`, `.ts`) will be converted to clean, standard **JavaScript / JSX** during production implementation (P04 onward).
- Production remains **Dark Mode only** (with Tailwind CSS v4 and Lucide React icons).

---

## 2. Global Component & Shell Mapping

| Prototype Component | Production Target | Purpose & Architecture | Conversion Requirements |
|---|---|---|---|
| `ui-prototype/src/components/layout/AppShell.tsx` | `frontend/src/components/layout/AppShell.jsx` (P04) | Master responsive application shell: sidebar, topbar, mobile drawer, AI quick-access | Convert TS to JSX; integrate with real `AuthContext` user role; remove mock switcher. |
| `ui-prototype/src/lib/navigation.ts` | `frontend/src/utils/navigation.js` (P04) | Role-based navigation tree generator (`navFor(user)`) | Convert to JS; map to `/app/student/*`, `/app/faculty/*`, `/app/admin/*` routes. |
| `ui-prototype/src/components/ui/AIBuddy.tsx` | `frontend/src/components/ai/AIBuddy.jsx` (P12) | Floating AI assistant bubble / trigger | Standalone JSX component with open/close state. |
| `ui-prototype/src/components/ui/DetailDrawer.jsx` | `frontend/src/components/ui/DetailDrawer.jsx` (P04) | Generic slide-over drawer for assignment & exam details | Re-use existing JSX patterns with Tailwind v4. |
| `ui-prototype/src/components/ui/Primitives.tsx` | `frontend/src/components/ui/Primitives.jsx` (P04) | Cards, badges, buttons, chips, status pills | Convert to JSX; unify styling tokens with `index.css`. |
| `ui-prototype/src/features/clara/ClaraModal.tsx` | `frontend/src/features/voice/ClaraModal.jsx` (P22) | Voice conversation modal (Vapi integration) | Convert to JSX; connect to secured FastAPI tools. |
| `ui-prototype/src/features/ai/CampusGptModal.tsx` | `frontend/src/features/ai/CampusGptModal.jsx` (P12) | Grounded multi-turn AI assistant chat | Connect to WebSocket / streaming backend API. |

---

## 3. Screen & Route Inventory Mapping

### 3.1 Public & Authentication Routes
| Prototype Source | Production Route | Production Component | Status | Notes |
|---|---|---|---|---|
| — | `/` | `frontend/src/features/prototype-visuals/LandingPage.jsx` | IMPLEMENTED | Preserve existing animated landing page |
| — | `/auth` | `frontend/src/features/prototype-visuals/AuthScreen.jsx` | IMPLEMENTED | Preserve existing auth with Google OAuth & Resend OTP |
| — | `/auth/callback` | Handled via `AuthRoutes.jsx` & `AuthContext.jsx` | IMPLEMENTED | One-time code exchange (WP4) |
| — | `/auth/forgot-password` | `frontend/src/features/auth/ForgotPassword.jsx` | IMPLEMENTED | Existing OTP reset flow |
| — | `/auth/reset-password` | `frontend/src/features/auth/ResetPassword.jsx` | IMPLEMENTED | Existing OTP reset flow |

---

### 3.2 Student Persona (`/app/student/*`)
| Prototype File | Proposed Production Route | Production Component | API Dependencies | Planned Phase |
|---|---|---|---|---|
| `features/student/StudentDashboardHome.tsx` | `/app/student` | `features/student/DashboardPage.jsx` | `GET /api/v1/students/me/dashboard` | **P05 / P06** |
| `features/student/StudentProfileAndAttendance.tsx` | `/app/student/profile` | `features/student/ProfilePage.jsx` | `GET /api/v1/students/me` | **P06** |
| `features/student/StudentProfileAndAttendance.tsx` | `/app/student/attendance` | `features/student/AttendancePage.jsx` | `GET /api/v1/attendance/me` | **P07** |
| `features/timetable/TimetableModule.tsx` | `/app/student/timetable` | `features/timetable/TimetablePage.jsx` | `GET /api/v1/timetable/me` | **P08** |
| `features/student/StudentAssignmentsPage.tsx` | `/app/student/assignments` | `features/student/AssignmentsPage.jsx` | `GET /api/v1/assignments` | **P09** |
| `features/student/StudentExamsNoticesDocs.tsx` | `/app/student/notices` | `features/student/NoticesPage.jsx` | `GET /api/v1/notices` | **P10** |
| `features/documents/LibraryPage.tsx` | `/app/student/documents` | `features/documents/DocumentLibrary.jsx` | `GET /api/v1/documents` | **P11** |
| `features/ai/CampusGptModal.tsx` | `/app/student/chat` | `features/ai/ChatWorkspace.jsx` | WebSocket `/ws/chat`, `/api/v1/ai/*` | **P12** |
| `features/student/StudentCareerModules.tsx` | `/app/student/placements` | `features/student/PlacementsPage.jsx` | `GET /api/v1/placements` | **P16** |
| `features/student/StudentCareerModules.tsx` | `/app/student/opportunities` | `features/student/OpportunitiesPage.jsx` | `GET /api/v1/opportunities` | **P17** |
| `features/student/StudentCareerModules.tsx` | `/app/student/courses` | `features/student/CoursesPage.jsx` | `GET /api/v1/courses` | **P18** |

---

### 3.3 Faculty Persona (`/app/faculty/*`)
| Prototype File | Proposed Production Route | Production Component | API Dependencies | Planned Phase |
|---|---|---|---|---|
| `features/faculty/FacultyModules.tsx` | `/app/faculty` | `features/faculty/DashboardPage.jsx` | `GET /api/v1/faculty/me/dashboard` | **P05 / P20** |
| `features/faculty/FacultyModules.tsx` | `/app/faculty/attendance` | `features/faculty/LiveAttendancePage.jsx` | `POST /api/v1/attendance/sessions` | **P07** |
| `features/timetable/TimetableModule.tsx` | `/app/faculty/timetable` | `features/faculty/TimetablePage.jsx` | `GET /api/v1/faculty/me/timetable` | **P08** |
| `features/faculty/FacultyModules.tsx` | `/app/faculty/assignments` | `features/faculty/AssignmentsPage.jsx` | `/api/v1/assignments` | **P09** |
| `features/faculty/FacultyApprovalsPage.tsx` | `/app/faculty/approvals` | `features/faculty/ApprovalsPage.jsx` | `/api/v1/faculty/approvals` | **P20** |
| `features/profile/StaffProfilePage.tsx` | `/app/faculty/profile` | `features/faculty/ProfilePage.jsx` | `GET /api/v1/faculty/me` | **P20** |

---

### 3.4 Admin Persona (`/app/admin/*`)
| Prototype File | Proposed Production Route | Production Component | API Dependencies | Planned Phase |
|---|---|---|---|---|
| `features/admin/AdminDashboard.tsx` | `/app/admin` | `features/admin/DashboardPage.jsx` | `GET /api/v1/admin/dashboard` | **P05 / P21** |
| `features/admin/AdminRoleRequests.tsx` | `/app/admin/role-requests` | `features/admin/RoleRequestsPage.jsx` | `GET/POST /api/v1/admin/role-requests/*` | **P21** (API ready in WP2) |
| `features/admin/AdminUsers.tsx` | `/app/admin/users` | `features/admin/UsersPage.jsx` | `/api/v1/admin/users` | **P21** |
| `features/admin/AdminDepartments.tsx` | `/app/admin/structure` | `features/admin/StructurePage.jsx` | `/api/v1/admin/structure` | **P21** |
| `features/admin/AdminTimetable.tsx` | `/app/admin/timetable` | `features/admin/TimetablePage.jsx` | `/api/v1/admin/timetable` | **P21** |
| `features/admin/AdminAttendance.tsx` | `/app/admin/attendance` | `features/admin/AttendancePage.jsx` | `/api/v1/admin/attendance` | **P21** |
| `features/admin/AdminAudit.tsx` | `/app/admin/audit` | `features/admin/AuditViewerPage.jsx` | `GET /api/v1/admin/audit-logs` | **P21** |

---

## 4. Design System & CSS Token Strategy

The production frontend uses Tailwind CSS v4 with dark mode defaults (`index.css`). The prototype defines dark stage canvas variables:

```css
:root {
  --canvas: #06070A;
  --card-dark: #0D0E12;
  --card-border: #1E222B;
  --accent-lime: #C6F432;
  --accent-sky: #7DB7FF;
  --ink: #FFFFFF;
  --ink-muted: #8C96A8;
}
```

In Phase P04, these variables will be consolidated into `frontend/src/index.css` to power the unified Dark Application Shell across Student, Faculty, and Admin interfaces without introducing third-party UI framework dependencies.

---

## 5. Audit Conclusion
- All screens, widgets, navigation paths, and design tokens have been mapped.
- Zero code copied into production during this read-only audit.
- Clear technical path established for **Phase P04 (Design System and Application Shell)**.
