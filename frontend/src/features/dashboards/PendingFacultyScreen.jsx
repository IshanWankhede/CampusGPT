import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Clock, ShieldAlert } from "lucide-react";
import { useAuth } from "../../context/AuthContext";
import { AppShell } from "../../components/layout/AppShell";
import { Badge, Button, Card } from "../../components/ui/Primitives";

export default function PendingFacultyScreen() {
  const { user, pendingRoleRequest, logout, logoutAll } = useAuth();
  const navigate = useNavigate();
  const [signingOut, setSigningOut] = useState(false);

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
      <div className="max-w-2xl mx-auto py-8 space-y-6">
        <div className="flex items-center justify-between border-b border-[#1e222b] pb-4">
          <div>
            <Badge variant="warning">APPROVAL PENDING</Badge>
            <h1 className="text-2xl font-bold text-white mt-2">
              Faculty Account Awaiting Approval
            </h1>
            <p className="text-xs text-slate-400 mt-1">
              Signed in as {user?.email || "campus user"} ({user?.college || "CampusGPT"})
            </p>
          </div>
        </div>

        <Card className="border-amber-500/30 bg-amber-950/10 space-y-4">
          <div className="flex items-start gap-3">
            <div className="w-9 h-9 rounded-lg bg-amber-500/15 border border-amber-500/30 flex items-center justify-center text-amber-300 shrink-0">
              <Clock className="w-5 h-5" />
            </div>
            <div className="space-y-1.5">
              <h2 className="text-sm font-semibold text-amber-200">
                Administrator Review In Progress
              </h2>
              <p className="text-xs text-slate-300 leading-relaxed">
                Your application for{" "}
                <strong>{pendingRoleRequest?.requested_role || "FACULTY"}</strong> access is pending review by your
                institution administrator. Teaching tools, attendance sessions, and faculty APIs remain locked until
                approved.
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2 text-[11px] text-slate-400 bg-[#0d0e12] border border-[#1e222b] rounded-lg px-3 py-2">
            <ShieldAlert className="w-4 h-4 text-slate-400 shrink-0" />
            <span>
              Request status: <strong className="text-amber-300">{pendingRoleRequest?.status || "PENDING"}</strong>
            </span>
          </div>
        </Card>

        <div className="flex flex-wrap gap-3">
          <Button variant="secondary" size="sm" loading={signingOut} onClick={handleSignOut}>
            Sign out
          </Button>
          <Button variant="ghost" size="sm" loading={signingOut} onClick={handleSignOutAll}>
            Sign out all devices
          </Button>
        </div>
      </div>
    </AppShell>
  );
}
