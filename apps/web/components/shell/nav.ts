import {
  Activity,
  BarChart3,
  BookOpen,
  Boxes,
  CloudRain,
  Database,
  FileText,
  Gauge,
  LayoutDashboard,
  LogIn,
  Sparkles,
  SquareStack,
  TrendingUp,
  type LucideIcon,
} from "lucide-react";

export type NavItem = { href: string; label: string; icon: LucideIcon };

export const PUBLIC_NAV: NavItem[] = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/monitoring", label: "Monitoring", icon: CloudRain },
  { href: "/predictions", label: "Predictions", icon: TrendingUp },
  { href: "/analytics", label: "Analytics", icon: BarChart3 },
  { href: "/reports", label: "Reports", icon: FileText },
  { href: "/evaluation", label: "Evaluation", icon: Gauge },
  { href: "/methodology", label: "Methodology", icon: BookOpen },
];

/** PUBLIC_NAV items from this index sit under "About the system" in the sidebar. */
export const ABOUT_FROM = 5;

export const ADMIN_NAV: NavItem[] = [{ href: "/login", label: "Sign in", icon: LogIn }];

/** Shown instead of "Sign in" once /auth/me says the user is an admin. */
export const ADMIN_LINKS: NavItem[] = [
  { href: "/admin", label: "Overview", icon: SquareStack },
  { href: "/admin/datasets", label: "Datasets", icon: Database },
  { href: "/admin/predictions", label: "Predictions", icon: Sparkles },
  { href: "/admin/models", label: "Models", icon: Boxes },
  { href: "/admin/activity", label: "Activity", icon: Activity },
];

/** /admin is active only on itself, so Overview does not light up on every admin page. */
export const isAdminActive = (pathname: string, href: string) => (href === "/admin" ? pathname === href : isActive(pathname, href));

/** Bottom tab bar shows the first 5 plus "More". */
export const TAB_COUNT = 5;

export const isActive = (pathname: string, href: string) => pathname === href || pathname.startsWith(href + "/");
