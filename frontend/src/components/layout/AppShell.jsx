import { useState } from 'react';
import { NavLink, useNavigate } from 'react-router-dom';
import {
  Menu,
  X,
  LogOut,
  Bell,
  Sparkles,
} from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { getNavItemsForRole } from '../../utils/navigation';
import { Badge } from '../ui/Primitives';

export function AppShell({ children, designations = [] }) {
  const { user, isPendingFaculty, logout } = useAuth();
  const navigate = useNavigate();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const role = user?.role || 'STUDENT';
  const badgeRole = isPendingFaculty ? 'PENDING FACULTY' : role;
  const navItems = getNavItemsForRole(role, { isPendingFaculty, designations });

  const handleLogout = async () => {
    await logout();
    navigate('/auth');
  };

  // Group items by group category
  const groups = navItems.reduce((acc, item) => {
    const g = item.group || 'General';
    if (!acc[g]) acc[g] = [];
    acc[g].push(item);
    return acc;
  }, {});

  return (
    <div className="min-h-screen bg-[#06070a] text-slate-100 flex flex-col md:flex-row antialiased">
      {/* Mobile Top Header */}
      <div className="md:hidden flex items-center justify-between px-4 py-3 bg-[#0d0e12] border-b border-[#1e222b] sticky top-0 z-40">
        <div className="flex items-center gap-2">
          <span className="font-extrabold text-lg tracking-tight text-white">Campus<span className="text-slate-400">GPT</span></span>
          <Badge variant="accent" size="sm">{badgeRole}</Badge>
        </div>
        <button
          onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
          className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-[#1a1d24]"
          aria-label="Toggle Navigation"
        >
          {mobileMenuOpen ? <X className="w-6 h-6" /> : <Menu className="w-6 h-6" />}
        </button>
      </div>

      {/* Sidebar (Desktop) */}
      <aside className={`
        fixed inset-y-0 left-0 z-50 w-64 bg-[#0d0e12] border-r border-[#1e222b] flex flex-col transition-transform duration-200 ease-in-out
        md:translate-x-0 md:static md:w-64 shrink-0
        ${mobileMenuOpen ? 'translate-x-0' : '-translate-x-full'}
      `}>
        {/* Brand */}
        <div className="p-5 flex items-center justify-between border-b border-[#1e222b]">
          <div className="flex items-center gap-2.5">
            <div className="w-7 h-7 rounded-lg bg-[#c6f432] flex items-center justify-center font-black text-black text-sm">
              C
            </div>
            <div className="font-extrabold tracking-tight text-lg text-white">
              Campus<span className="text-slate-400">GPT</span>
            </div>
          </div>
          <Badge variant="neutral" size="sm">{badgeRole}</Badge>
        </div>

        {/* Navigation Groups */}
        <div className="flex-1 overflow-y-auto px-3 py-4 space-y-6">
          {Object.entries(groups).map(([groupTitle, items]) => (
            <div key={groupTitle}>
              <div className="px-3 mb-2 text-[10px] font-semibold tracking-wider text-slate-500 uppercase">
                {groupTitle}
              </div>
              <nav className="space-y-1">
                {items.map((item) => {
                  const Icon = item.icon;
                  return (
                    <NavLink
                      key={item.path}
                      to={item.path}
                      end={item.path.split('/').length <= 3}
                      onClick={() => setMobileMenuOpen(false)}
                      className={({ isActive }) => `
                        flex items-center gap-3 px-3 py-2 rounded-lg text-xs font-medium transition-colors
                        ${isActive
                          ? 'bg-[#1a1d24] text-white border border-[#2d3340]'
                          : 'text-slate-400 hover:text-slate-200 hover:bg-[#13151b]'}
                      `}
                    >
                      <Icon className="w-4 h-4 shrink-0" />
                      <span className="truncate">{item.label}</span>
                    </NavLink>
                  );
                })}
              </nav>
            </div>
          ))}
        </div>

        {/* User Card & Logout Footer */}
        <div className="p-3 border-t border-[#1e222b] bg-[#090a0d]">
          <div className="flex items-center justify-between p-2 rounded-lg bg-[#13151b] border border-[#1e222b]">
            <div className="flex items-center gap-2.5 min-w-0">
              <div className="w-8 h-8 rounded-full bg-slate-700 flex items-center justify-center text-xs font-bold text-white uppercase shrink-0">
                {user?.full_name?.charAt(0) || 'U'}
              </div>
              <div className="min-w-0 flex-1">
                <div className="text-xs font-semibold text-white truncate">{user?.full_name || 'User'}</div>
                <div className="text-[10px] text-slate-400 truncate">{user?.email || ''}</div>
              </div>
            </div>
            <button
              onClick={handleLogout}
              title="Sign Out"
              className="p-1.5 rounded-lg text-slate-400 hover:text-rose-400 hover:bg-[#1a1d24] transition-colors"
            >
              <LogOut className="w-4 h-4" />
            </button>
          </div>
        </div>
      </aside>

      {/* Main Content Area */}
      <main className="flex-1 flex flex-col min-w-0 overflow-y-auto">
        {/* Top bar on desktop */}
        <header className="hidden md:flex items-center justify-between px-8 py-3.5 bg-[#090a0d] border-b border-[#1e222b]">
          <div className="text-xs font-medium text-slate-400">
            Institution: <span className="text-slate-200 font-semibold">{user?.college || 'CampusGPT'}</span>
          </div>
          <div className="flex items-center gap-3">
            <button
              className="p-1.5 rounded-lg text-slate-400 hover:text-slate-200 hover:bg-[#1a1d24] transition-colors"
              title="Notifications"
            >
              <Bell className="w-4 h-4" />
            </button>
            <div className="h-4 w-px bg-[#1e222b]" />
            <div className="flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-[#13151b] border border-[#2d3340] text-xs text-slate-300">
              <Sparkles className="w-3.5 h-3.5 text-[#c6f432]" />
              <span>AI Grounded</span>
            </div>
          </div>
        </header>

        {/* Page view container */}
        <div className="flex-1 p-4 md:p-8">
          {children}
        </div>
      </main>

      {/* Mobile backdrop */}
      {mobileMenuOpen && (
        <div
          className="fixed inset-0 bg-black/60 z-40 md:hidden"
          onClick={() => setMobileMenuOpen(false)}
        />
      )}
    </div>
  );
}
