import { NavLink } from "react-router-dom";
import {
  HomeIcon, TicketIcon, UsersIcon, ChartBarIcon, Cog6ToothIcon,
  WrenchScrewdriverIcon, BuildingOffice2Icon, ShieldCheckIcon,
} from "@heroicons/react/24/outline";
import { useAuth } from "@/context/AuthContext";
import clsx from "clsx";
import type { UserRole } from "@/types";

interface NavItem {
  to: string;
  label: string;
  icon: typeof HomeIcon;
  roles: UserRole[];
}

const NAV_ITEMS: NavItem[] = [
  { to: "/", label: "Dashboard", icon: HomeIcon, roles: ["employee", "engineer", "team_lead", "manager", "super_admin"] },
  { to: "/tickets/new", label: "Raise Ticket", icon: TicketIcon, roles: ["employee"] },
  { to: "/tickets", label: "My Tickets", icon: TicketIcon, roles: ["employee"] },
  { to: "/tickets", label: "Assigned Tickets", icon: WrenchScrewdriverIcon, roles: ["engineer"] },
  { to: "/tickets", label: "Team Tickets", icon: TicketIcon, roles: ["team_lead"] },
  { to: "/tickets", label: "All Tickets", icon: TicketIcon, roles: ["manager", "super_admin"] },
  { to: "/analytics", label: "Analytics", icon: ChartBarIcon, roles: ["manager", "team_lead", "super_admin"] },
  { to: "/users", label: "Users", icon: UsersIcon, roles: ["super_admin"] },
  { to: "/org", label: "Departments & Branches", icon: BuildingOffice2Icon, roles: ["super_admin"] },
  { to: "/admin", label: "System Controls", icon: ShieldCheckIcon, roles: ["super_admin"] },
  { to: "/settings", label: "Settings", icon: Cog6ToothIcon, roles: ["employee", "engineer", "team_lead", "manager", "super_admin"] },
];

export function Sidebar() {
  const { user } = useAuth();
  if (!user) return null;

  const items = NAV_ITEMS.filter((item) => item.roles.includes(user.role));
  // de-dupe by `to` while preferring the role-specific label already filtered above
  const seen = new Set<string>();
  const deduped = items.filter((item) => {
    const key = item.to + item.label;
    if (seen.has(key)) return false;
    seen.add(key);
    return true;
  });

  return (
    <aside className="w-64 shrink-0 bg-surface border-r border-line flex flex-col h-screen sticky top-0">
      <div className="px-5 py-5 border-b border-line">
        <div className="flex items-center gap-2">
          <div className="w-8 h-8 rounded-lg bg-signal/15 border border-signal/40 flex items-center justify-center">
            <span className="text-signal font-mono font-bold text-sm">R</span>
          </div>
          <div>
            <p className="font-display font-semibold text-sm leading-tight">ResolveAI</p>
            <p className="text-[11px] text-muted leading-tight">Enterprise Service Desk</p>
          </div>
        </div>
      </div>

      <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
        {deduped.map((item) => (
          <NavLink
            key={item.to + item.label}
            to={item.to}
            end={item.to === "/"}
            className={({ isActive }) =>
              clsx(
                "flex items-center gap-3 px-3 py-2 rounded-lg text-sm transition-colors",
                isActive
                  ? "bg-signal/10 text-signal border border-signal/30"
                  : "text-muted hover:text-primary hover:bg-surface-2 border border-transparent"
              )
            }
          >
            <item.icon className="w-4.5 h-4.5" />
            {item.label}
          </NavLink>
        ))}
      </nav>

      <div className="px-4 py-4 border-t border-line">
        <p className="text-xs text-muted">Signed in as</p>
        <p className="text-sm font-medium truncate">{user.full_name}</p>
        <p className="text-[11px] text-muted capitalize">{user.role.replace("_", " ")}</p>
      </div>
    </aside>
  );
}
