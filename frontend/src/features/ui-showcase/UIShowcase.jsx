import {
  Users,
  GraduationCap,
  Calendar,
  Clock,
  Sparkles,
  ArrowUpRight,
} from 'lucide-react';
import { Button, Card, StatCard, Badge, EmptyState } from '../../components/ui/Primitives';

export default function UIShowcase() {
  return (
    <div className="space-y-8 max-w-5xl mx-auto">
      <div>
        <div className="flex items-center gap-2 mb-1">
          <Badge variant="accent">DEV SHOWCASE</Badge>
          <span className="text-xs text-slate-500">P04 Design System</span>
        </div>
        <h1 className="text-2xl font-bold tracking-tight text-white">Component Design System</h1>
        <p className="text-xs text-slate-400 mt-1">
          Verified Tailwind CSS v4 tokens and accessible UI primitives for the CampusGPT Dark App Shell.
        </p>
      </div>

      {/* Buttons */}
      <Card>
        <h2 className="text-sm font-semibold text-slate-200 mb-4">Button Variants</h2>
        <div className="flex flex-wrap gap-3 items-center">
          <Button variant="primary">Primary Button</Button>
          <Button variant="secondary">Secondary Button</Button>
          <Button variant="accent">Accent Action</Button>
          <Button variant="ghost">Ghost Button</Button>
          <Button variant="danger">Danger Action</Button>
          <Button variant="primary" icon={Sparkles}>With Icon</Button>
          <Button variant="secondary" loading>Loading</Button>
          <Button variant="secondary" disabled>Disabled</Button>
        </div>
      </Card>

      {/* Badges */}
      <Card>
        <h2 className="text-sm font-semibold text-slate-200 mb-4">Status Badges</h2>
        <div className="flex flex-wrap gap-2.5 items-center">
          <Badge variant="neutral">Neutral Status</Badge>
          <Badge variant="success">Active Session</Badge>
          <Badge variant="warning">Pending Approval</Badge>
          <Badge variant="danger">Attendance Deficit</Badge>
          <Badge variant="sky">4th Year Eligible</Badge>
          <Badge variant="accent">AI Grounded</Badge>
        </div>
      </Card>

      {/* Stat Cards */}
      <div>
        <h2 className="text-sm font-semibold text-slate-200 mb-4">Stat Cards</h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <StatCard
            label="Attendance Rate"
            value="89.4%"
            change="+2.1%"
            trend="positive"
            icon={Users}
            description="above 75% threshold"
          />
          <StatCard
            label="Cumulative GPA"
            value="8.72"
            change="Top 10%"
            trend="positive"
            icon={GraduationCap}
            description="Semester 5"
          />
          <StatCard
            label="Upcoming Lectures"
            value="4 Today"
            icon={Calendar}
            description="Next: Operating Systems"
          />
          <StatCard
            label="Pending Tasks"
            value="2 Due"
            change="1 Overdue"
            trend="negative"
            icon={Clock}
            description="Assignments"
          />
        </div>
      </div>

      {/* Empty State */}
      <Card>
        <h2 className="text-sm font-semibold text-slate-200 mb-4">Empty State Pattern</h2>
        <EmptyState
          icon={Calendar}
          title="No lectures scheduled for today"
          description="Enjoy your day or catch up on assigned readings and notes in your document library."
          action={<Button variant="secondary" size="sm" icon={ArrowUpRight}>Explore Courses</Button>}
        />
      </Card>
    </div>
  );
}
