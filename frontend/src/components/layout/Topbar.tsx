import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { BellIcon, SunIcon, MoonIcon, ArrowRightOnRectangleIcon } from "@heroicons/react/24/outline";
import { useTheme } from "@/context/ThemeContext";
import { useAuth } from "@/context/AuthContext";
import { notificationsApi } from "@/api/endpoints";
import { formatDistanceToNow } from "date-fns";

export function Topbar({ title }: { title: string }) {
  const { theme, toggle } = useTheme();
  const { logout } = useAuth();
  const [open, setOpen] = useState(false);
  const queryClient = useQueryClient();

  const { data: notifications } = useQuery({
    queryKey: ["notifications"],
    queryFn: () => notificationsApi.list().then((r) => r.data),
    refetchInterval: 30000,
  });

  const unreadCount = notifications?.filter((n) => !n.is_read).length ?? 0;

  const markAllRead = async () => {
    await notificationsApi.markAllRead();
    queryClient.invalidateQueries({ queryKey: ["notifications"] });
  };

  return (
    <header className="h-16 border-b border-line bg-surface/70 backdrop-blur sticky top-0 z-20 flex items-center justify-between px-6">
      <h1 className="font-display font-semibold text-lg">{title}</h1>

      <div className="flex items-center gap-2">
        <button
          onClick={toggle}
          className="p-2 rounded-lg hover:bg-surface-2 text-muted hover:text-primary transition-colors"
          aria-label="Toggle theme"
        >
          {theme === "dark" ? <SunIcon className="w-5 h-5" /> : <MoonIcon className="w-5 h-5" />}
        </button>

        <div className="relative">
          <button
            onClick={() => setOpen((o) => !o)}
            className="p-2 rounded-lg hover:bg-surface-2 text-muted hover:text-primary transition-colors relative"
            aria-label="Notifications"
          >
            <BellIcon className="w-5 h-5" />
            {unreadCount > 0 && (
              <span className="absolute -top-0.5 -right-0.5 bg-ember text-white text-[10px] rounded-full w-4 h-4 flex items-center justify-center">
                {unreadCount > 9 ? "9+" : unreadCount}
              </span>
            )}
          </button>

          {open && (
            <div className="absolute right-0 mt-2 w-80 bg-surface border border-line rounded-xl shadow-xl overflow-hidden">
              <div className="flex items-center justify-between px-4 py-3 border-b border-line">
                <span className="text-sm font-medium">Notifications</span>
                <button onClick={markAllRead} className="text-xs text-signal hover:underline">
                  Mark all read
                </button>
              </div>
              <div className="max-h-80 overflow-y-auto">
                {!notifications || notifications.length === 0 ? (
                  <p className="text-sm text-muted px-4 py-6 text-center">No notifications yet.</p>
                ) : (
                  notifications.slice(0, 15).map((n) => (
                    <div key={n.id} className={`px-4 py-3 border-b border-line last:border-0 ${!n.is_read ? "bg-signal/5" : ""}`}>
                      <p className="text-sm font-medium">{n.title}</p>
                      <p className="text-xs text-muted mt-0.5 line-clamp-2">{n.message}</p>
                      <p className="text-[10px] text-muted mt-1">
                        {formatDistanceToNow(new Date(n.created_at), { addSuffix: true })}
                      </p>
                    </div>
                  ))
                )}
              </div>
            </div>
          )}
        </div>

        <button
          onClick={logout}
          className="p-2 rounded-lg hover:bg-ember/10 text-muted hover:text-ember transition-colors"
          aria-label="Log out"
        >
          <ArrowRightOnRectangleIcon className="w-5 h-5" />
        </button>
      </div>
    </header>
  );
}
