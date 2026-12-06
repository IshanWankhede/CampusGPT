import { useEffect, useState } from "react";
import { BookOpen, Calendar, FileCheck2, GraduationCap, Megaphone, UserCheck } from "lucide-react";
import { useAuth } from "../../context/AuthContext";
import { apiFetch } from "../../services/api";
import { AppShell } from "../../components/layout/AppShell";
import { Badge, Button, Card, EmptyState, StatCard } from "../../components/ui/Primitives";
import { useDashboardSummary } from "./useDashboardSummary";

export default function StudentDashboardPage() {
  const { user } = useAuth();
  const { summary, loading, error, refresh } = useDashboardSummary(true);
  const [enrolments, setEnrolments] = useState([]);

  useEffect(() => {
    let active = true;
    apiFetch("/structure/my-enrolments")
      .then((rows) => {
        if (active && Array.isArray(rows)) setEnrolments(rows);
      })
      .catch(() => {
        if (active) setEnrolments([]);
      });
    return () => {
      active = false;
    };
  }, []);

  const profile = summary?.student_profile;

  return (
    <AppShell>
      <div className="max-w-6xl mx-auto space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 border-b border-[#1e222b] pb-4">
          <div>
            <div className="flex items-center gap-2 mb-1">
              <Badge variant="accent">STUDENT</Badge>
              <span className="text-xs text-slate-400">
                {summary?.institution?.name || user?.college || "CampusGPT"}
              </span>
            </div>
            <h1 className="text-2xl font-bold tracking-tight text-white">
              Welcome, {user?.full_name || "Student"}
            </h1>
            <p className="text-xs text-slate-400 mt-1">
              {profile?.roll_no ? `Roll No: ${profile.roll_no}` : "Student academic workspace"}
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
            label="Active Enrolments"
            value={loading ? "—" : String(summary?.enrolments_count ?? enrolments.length)}
            icon={BookOpen}
            description="Current semester classes"
          />
          <StatCard
            label="Attendance"
            value="—"
            icon={UserCheck}
            description="Available when P07 launches"
          />
          <StatCard
            label="Pending Assignments"
            value="—"
            icon={FileCheck2}
            description="Available when P09 launches"
          />
          <StatCard
            label="Academic Standing"
            value={profile?.prn ? `PRN ${profile.prn}` : "Unlinked"}
            icon={GraduationCap}
            description="Profile registration"
          />
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <Card>
            <h2 className="text-sm font-semibold text-white mb-4">Enrolled Classes</h2>
            {enrolments.length === 0 ? (
              <EmptyState
                icon={Calendar}
                title="No active class enrolments yet"
                description="Once your institution administrator links your student profile to classes, your schedule and courses will appear here."
              />
            ) : (
              <div className="space-y-2">
                {enrolments.map((item) => (
                  <div
                    key={item.id}
                    className="flex items-center justify-between p-3 rounded-lg bg-[#13151b] border border-[#1e222b] text-xs"
                  >
                    <span className="font-medium text-white">Class ID: {item.class_id}</span>
                    <Badge variant="success">{item.status}</Badge>
                  </div>
                ))}
              </div>
            )}
          </Card>

          <Card>
            <h2 className="text-sm font-semibold text-white mb-4">Recent Notices</h2>
            <EmptyState
              icon={Megaphone}
              title="No notices published"
              description="Department and campus-wide announcements will appear here as soon as notices are active."
            />
          </Card>
        </div>
      </div>
    </AppShell>
  );
}
