import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../../context/AuthContext";
import { AppShell } from "../../components/layout/AppShell";
import { Card, Button, Badge } from "../../components/ui/Primitives";
import { Sparkles } from "lucide-react";

export default function DashboardPlaceholder({ roleView }) {
  const { user, role, isPendingFaculty, pendingRoleRequest, logout, logoutAll } = useAuth();
  const navigate = useNavigate();
  const [signingOut, setSigningOut] = useState(false);

  const displayRole = (roleView || role || "user").toUpperCase();

  const handleSignOut = async () => {
    setSigningOut(true);
    try {
      await logout();
    } finally {
      navigate("/", { replace: true });
    }
  };

  const handleSignOutAll = async () => {
    setSigningOut(true);
    try {
      await logoutAll();
    } finally {
      navigate("/", { replace: true });
    }
  };

  return (
    <AppShell>
      <div className="max-w-4xl mx-auto space-y-6">
        {/* Welcome Banner */}
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 pb-4 border-b border-[#1e222b]">
          <div>
            <div className="flex items-center gap-2 mb-1">
              <Badge variant="accent">{displayRole}</Badge>
              <span className="text-xs text-slate-500">Institution: {user?.college || 'CampusGPT'}</span>
            </div>
            <h1 className="text-2xl font-bold tracking-tight text-white">
              Welcome back, {user?.full_name || "Campus User"} 👋
            </h1>
            <p className="text-xs text-slate-400 mt-1">
              Your academic workspace is ready.
            </p>
          </div>
          <div className="flex items-center gap-2">
            <Button
              variant="secondary"
              size="sm"
              loading={signingOut}
              onClick={handleSignOut}
            >
              Sign out
            </Button>
            <Button
              variant="ghost"
              size="sm"
              loading={signingOut}
              onClick={handleSignOutAll}
            >
              Sign out all
            </Button>
          </div>
        </div>

        {/* Pending Faculty Notice Banner */}
        {isPendingFaculty && (
          <div
            role="status"
            className="p-4 rounded-xl border border-amber-500/30 bg-amber-500/10 text-amber-200 text-xs leading-relaxed text-left"
          >
            <div className="flex items-center gap-2 font-semibold text-amber-300 mb-1">
              <span className="w-2 h-2 rounded-full bg-amber-400 animate-pulse" />
              Faculty Account Pending Verification
            </div>
            <p>
              Your application for <strong>{pendingRoleRequest?.requested_role || "FACULTY"}</strong> role is
              currently undergoing administrator review. In the meantime, you have full access to student
              capabilities.
            </p>
          </div>
        )}

        {/* Dashboard Status Card */}
        <Card>
          <div className="flex items-center gap-3 mb-3">
            <div className="w-8 h-8 rounded-lg bg-[#c6f432]/10 border border-[#c6f432]/30 flex items-center justify-center text-[#c6f432]">
              <Sparkles className="w-4 h-4" />
            </div>
            <div>
              <h2 className="text-sm font-semibold text-white">Application Shell Active (Phase P04)</h2>
              <p className="text-xs text-slate-400">Dark-mode design system with responsive sidebar navigation.</p>
            </div>
          </div>
          <p className="text-xs text-slate-400 leading-relaxed">
            Your <strong>{displayRole}</strong> workspace has been upgraded with the unified dark Application Shell. Academic modules (attendance, timetable, assignments, documents) will connect to the live database in Stage 2.
          </p>
        </Card>
      </div>
    </AppShell>
  );
}
