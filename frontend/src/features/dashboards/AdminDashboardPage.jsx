import { useCallback, useEffect, useState } from "react";
import { Building2, Check, Layers, UserCheck, Users, X } from "lucide-react";
import { useAuth } from "../../context/AuthContext";
import { apiFetch } from "../../services/api";
import { AppShell } from "../../components/layout/AppShell";
import { Badge, Button, Card, EmptyState, StatCard } from "../../components/ui/Primitives";
import { useDashboardSummary } from "./useDashboardSummary";

export default function AdminDashboardPage() {
  const { user } = useAuth();
  const { summary, loading, error, refresh } = useDashboardSummary(true);
  const [roleRequests, setRoleRequests] = useState([]);
  const [actionError, setActionError] = useState(null);
  const [busyId, setBusyId] = useState(null);
  const [requestsTick, setRequestsTick] = useState(0);

  useEffect(() => {
    let active = true;
    apiFetch("/admin/role-requests?status=PENDING")
      .then((rows) => {
        if (active) setRoleRequests(Array.isArray(rows) ? rows : []);
      })
      .catch(() => {
        if (active) setRoleRequests([]);
      });
    return () => {
      active = false;
    };
  }, [requestsTick]);

  const reloadRequests = useCallback(() => {
    setRequestsTick((t) => t + 1);
  }, []);

  const handleReview = async (requestId, decision) => {
    setBusyId(requestId);
    setActionError(null);
    try {
      await apiFetch(`/admin/role-requests/${requestId}/${decision}`, {
        method: "POST",
        body: JSON.stringify({}),
      });
      reloadRequests();
      refresh();
    } catch (err) {
      setActionError(err.message || `Failed to ${decision} role request`);
    } finally {
      setBusyId(null);
    }
  };

  const counts = summary?.admin_counts || {};

  return (
    <AppShell>
      <div className="max-w-6xl mx-auto space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 border-b border-[#1e222b] pb-4">
          <div>
            <div className="flex items-center gap-2 mb-1">
              <Badge variant="accent">ADMIN</Badge>
              <span className="text-xs text-slate-400">
                {summary?.institution?.name || "Global Institution Scope"}
              </span>
            </div>
            <h1 className="text-2xl font-bold tracking-tight text-white">
              Governance & Structure Overview
            </h1>
            <p className="text-xs text-slate-400 mt-1">
              Signed in as {user?.full_name || "Administrator"}
            </p>
          </div>
          <Button
            variant="secondary"
            size="sm"
            loading={loading}
            onClick={() => {
              refresh();
              reloadRequests();
            }}
          >
            Refresh
          </Button>
        </div>

        {(error || actionError) && (
          <Card className="border-rose-500/30 bg-rose-950/20 text-rose-200 text-xs">
            {error || actionError}
          </Card>
        )}

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <StatCard
            label="Departments"
            value={loading ? "—" : String(counts.departments_count ?? 0)}
            icon={Building2}
            description="Configured academic units"
          />
          <StatCard
            label="Branches"
            value={loading ? "—" : String(counts.branches_count ?? 0)}
            icon={Layers}
            description={`Programs: ${counts.programs_count ?? 0}`}
          />
          <StatCard
            label="Active Classes"
            value={loading ? "—" : String(counts.classes_count ?? 0)}
            icon={Users}
            description={`Subjects: ${counts.subjects_count ?? 0}`}
          />
          <StatCard
            label="Pending Role Requests"
            value={loading ? "—" : String(counts.pending_role_requests_count ?? roleRequests.length)}
            icon={UserCheck}
            description="Faculty approvals awaiting review"
          />
        </div>

        <Card>
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-sm font-semibold text-white">Pending Faculty Role Requests</h2>
            <Badge variant="warning">{roleRequests.length} Pending</Badge>
          </div>

          {roleRequests.length === 0 ? (
            <EmptyState
              icon={UserCheck}
              title="No pending role requests"
              description="Faculty registration requests awaiting administrator approval will appear here."
            />
          ) : (
            <div className="space-y-3">
              {roleRequests.map((req) => (
                <div
                  key={req.id}
                  className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 p-3.5 rounded-lg bg-[#13151b] border border-[#1e222b]"
                >
                  <div className="min-w-0">
                    <div className="text-xs font-semibold text-white truncate">{req.applicant_email}</div>
                    <div className="text-[11px] text-slate-400">
                      Requested: {req.requested_role} · Submitted {new Date(req.created_at).toLocaleDateString()}
                    </div>
                  </div>
                  <div className="flex items-center gap-2 shrink-0">
                    <Button
                      variant="accent"
                      size="sm"
                      icon={Check}
                      loading={busyId === req.id}
                      onClick={() => handleReview(req.id, "approve")}
                    >
                      Approve
                    </Button>
                    <Button
                      variant="secondary"
                      size="sm"
                      icon={X}
                      loading={busyId === req.id}
                      onClick={() => handleReview(req.id, "reject")}
                    >
                      Reject
                    </Button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </Card>
      </div>
    </AppShell>
  );
}
