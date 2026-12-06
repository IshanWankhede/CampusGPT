import { useEffect, useState } from "react";
import { BookOpen, Calendar, ScanFace, Users } from "lucide-react";
import { useAuth } from "../../context/AuthContext";
import { apiFetch } from "../../services/api";
import { AppShell } from "../../components/layout/AppShell";
import { Badge, Button, Card, EmptyState, StatCard } from "../../components/ui/Primitives";
import PendingFacultyScreen from "./PendingFacultyScreen";
import { useDashboardSummary } from "./useDashboardSummary";

export default function FacultyDashboardPage() {
  const { user, isPendingFaculty } = useAuth();
  const { summary, loading, error, refresh } = useDashboardSummary(!isPendingFaculty);
  const [assignments, setAssignments] = useState([]);

  useEffect(() => {
    if (isPendingFaculty) return undefined;
    let active = true;
    apiFetch("/structure/my-assignments")
      .then((rows) => {
        if (active && Array.isArray(rows)) setAssignments(rows);
      })
      .catch(() => {
        if (active) setAssignments([]);
      });
    return () => {
      active = false;
    };
  }, [isPendingFaculty]);

  if (isPendingFaculty) {
    return <PendingFacultyScreen />;
  }

  const designations = summary?.active_designations || [];

  return (
    <AppShell designations={designations}>
      <div className="max-w-6xl mx-auto space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 border-b border-[#1e222b] pb-4">
          <div>
            <div className="flex flex-wrap items-center gap-2 mb-1">
              <Badge variant="accent">FACULTY</Badge>
              {designations.map((d) => (
                <Badge key={`${d.code}-${d.department_id || "global"}`} variant="sky">
                  {d.code}
                </Badge>
              ))}
              <span className="text-xs text-slate-400">
                {summary?.institution?.name || user?.college || "CampusGPT"}
              </span>
            </div>
            <h1 className="text-2xl font-bold tracking-tight text-white">
              Welcome, {user?.full_name || "Faculty"}
            </h1>
            <p className="text-xs text-slate-400 mt-1">
              {summary?.faculty_profile?.title || "Faculty teaching and department workspace"}
            </p>
          </div>
          <Button variant="secondary" size="sm" onClick={refresh} loading={loading}>
            Refresh
          </Button>
        </div>

        {error && (
          <Card className="border-rose-500/30 bg-rose-950/20 text-rose-200 text-xs">
            {error}
          </Card>
        )}

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <StatCard
            label="Teaching Assignments"
            value={loading ? "—" : String(summary?.faculty_assignments_count ?? assignments.length)}
            icon={BookOpen}
            description="Assigned subjects & classes"
          />
          <StatCard
            label="Active Designations"
            value={loading ? "—" : String(designations.length)}
            icon={Users}
            description="Scoped leadership roles"
          />
          <StatCard
            label="Live Attendance"
            value="Ready"
            icon={ScanFace}
            description="Sessions arrive in P07"
          />
          <StatCard
            label="Timetable Slots"
            value="—"
            icon={Calendar}
            description="Schedule arrives in P08"
          />
        </div>

        <Card>
          <h2 className="text-sm font-semibold text-white mb-4">Assigned Classes & Subjects</h2>
          {assignments.length === 0 ? (
            <EmptyState
              icon={BookOpen}
              title="No teaching assignments yet"
              description="Once an administrator assigns your subjects and classes, they will appear here for attendance and evaluations."
            />
          ) : (
            <div className="space-y-2">
              {assignments.map((item) => (
                <div
                  key={item.id}
                  className="flex flex-wrap items-center justify-between gap-2 p-3 rounded-lg bg-[#13151b] border border-[#1e222b] text-xs"
                >
                  <span className="font-medium text-white">
                    Subject: {item.subject_id} · Class: {item.class_id}
                  </span>
                  <Badge variant="neutral">Assigned</Badge>
                </div>
              ))}
            </div>
          )}
        </Card>
      </div>
    </AppShell>
  );
}
