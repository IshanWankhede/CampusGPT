import { Construction } from "lucide-react";
import { useLocation } from "react-router-dom";
import { AppShell } from "../../components/layout/AppShell";
import { Badge, Card, EmptyState } from "../../components/ui/Primitives";
import { useAuth } from "../../context/AuthContext";
import PendingFacultyScreen from "./PendingFacultyScreen";

export default function ModulePlaceholderPage({ title }) {
  const { isPendingFaculty, role } = useAuth();
  const location = useLocation();

  if (isPendingFaculty && location.pathname.startsWith("/app/faculty")) {
    return <PendingFacultyScreen />;
  }

  return (
    <AppShell>
      <div className="max-w-4xl mx-auto space-y-6">
        <div className="border-b border-[#1e222b] pb-4">
          <Badge variant="neutral">{role || "WORKSPACE"}</Badge>
          <h1 className="text-2xl font-bold text-white mt-2">{title || "Module Workspace"}</h1>
          <p className="text-xs text-slate-400 mt-1">Route: {location.pathname}</p>
        </div>

        <Card>
          <EmptyState
            icon={Construction}
            title={`${title || "This module"} will connect in Stage 2`}
            description="Role navigation and backend authorization boundaries are active. Module-specific endpoints and live views will populate here incrementally."
          />
        </Card>
      </div>
    </AppShell>
  );
}
