import {
  LayoutDashboard,
  UserCheck,
  Calendar,
  FileCheck2,
  GraduationCap,
  Megaphone,
  FolderOpen,
  Bot,
  Rocket,
  BookOpen,
  Users,
  ScanFace,
  BarChart3,
  Building2,
  ShieldAlert,
  Settings,
  User,
  Clock,
} from 'lucide-react';

/**
 * Returns clean, authorized navigation items based on user role and pending status.
 * UX helper only; backend enforces security on every API endpoint.
 */
export function getNavItemsForRole(role, options = {}) {
  const { isPendingFaculty = false, designations = [] } = options;
  const normalizedRole = (role || '').toUpperCase();

  if (isPendingFaculty) {
    return [
      { label: 'Approval Status', path: '/app/faculty', icon: Clock, group: 'Verification' },
    ];
  }

  if (normalizedRole === 'STUDENT') {
    return [
      { label: 'Overview', path: '/app/student', icon: LayoutDashboard, group: 'Main' },
      { label: 'Attendance', path: '/app/student/attendance', icon: UserCheck, group: 'Academics' },
      { label: 'Timetable', path: '/app/student/timetable', icon: Calendar, group: 'Academics' },
      { label: 'Assignments', path: '/app/student/assignments', icon: FileCheck2, group: 'Academics' },
      { label: 'Exams', path: '/app/student/exams', icon: GraduationCap, group: 'Academics' },
      { label: 'Notices', path: '/app/student/notices', icon: Megaphone, group: 'Campus' },
      { label: 'Documents', path: '/app/student/documents', icon: FolderOpen, group: 'Campus' },
      { label: 'CampusGPT AI', path: '/app/student/chat', icon: Bot, group: 'AI & Career' },
      { label: 'Opportunities', path: '/app/student/opportunities', icon: Rocket, group: 'AI & Career' },
      { label: 'Courses', path: '/app/student/courses', icon: BookOpen, group: 'AI & Career' },
      { label: 'Profile', path: '/app/student/profile', icon: User, group: 'Account' },
    ];
  }

  if (normalizedRole === 'FACULTY') {
    const activeCodes = new Set(designations.map((d) => (d.code || '').toUpperCase()));
    const hasApprovalsAccess =
      activeCodes.has('HOD') || activeCodes.has('OPPORTUNITIES_COORDINATOR') || activeCodes.has('PLACEMENT_COORDINATOR');

    const items = [
      { label: 'Overview', path: '/app/faculty', icon: LayoutDashboard, group: 'Main' },
      { label: 'Live Attendance', path: '/app/faculty/attendance', icon: ScanFace, group: 'Teaching' },
      { label: 'Timetable', path: '/app/faculty/timetable', icon: Calendar, group: 'Teaching' },
      { label: 'Assignments', path: '/app/faculty/assignments', icon: FileCheck2, group: 'Teaching' },
    ];
    if (hasApprovalsAccess) {
      items.push({ label: 'Approvals', path: '/app/faculty/approvals', icon: FileCheck2, group: 'Career & Liaison' });
    }
    items.push(
      { label: 'Notices', path: '/app/faculty/notices', icon: Megaphone, group: 'Department' },
      { label: 'Students', path: '/app/faculty/students', icon: Users, group: 'Department' },
      { label: 'Analytics', path: '/app/faculty/analytics', icon: BarChart3, group: 'Department' },
      { label: 'Profile', path: '/app/faculty/profile', icon: User, group: 'Account' },
      { label: 'CampusGPT AI', path: '/app/faculty/chat', icon: Bot, group: 'AI' },
    );
    return items;
  }

  // Admin
  return [
    { label: 'Overview', path: '/app/admin', icon: LayoutDashboard, group: 'Overview' },
    { label: 'Role Requests', path: '/app/admin/role-requests', icon: UserCheck, group: 'Governance' },
    { label: 'Users & Roles', path: '/app/admin/users', icon: Users, group: 'Governance' },
    { label: 'Academic Structure', path: '/app/admin/structure', icon: Building2, group: 'Governance' },
    { label: 'Timetable Editor', path: '/app/admin/timetable', icon: Calendar, group: 'Governance' },
    { label: 'Attendance Audit', path: '/app/admin/attendance', icon: ShieldAlert, group: 'Governance' },
    { label: 'Audit Logs', path: '/app/admin/audit', icon: FileCheck2, group: 'System' },
    { label: 'Settings', path: '/app/admin/settings', icon: Settings, group: 'System' },
  ];
}
