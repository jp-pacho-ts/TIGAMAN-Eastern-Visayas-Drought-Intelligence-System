import { BarChart3, BookOpen, CloudRain, FileText, Gauge, LayoutDashboard, LogIn, TrendingUp, type LucideIcon } from "lucide-react";

export type NavItem = { href: string; label: string; icon: LucideIcon };

export const PUBLIC_NAV: NavItem[] = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/monitoring", label: "Monitoring", icon: CloudRain },
  { href: "/predictions", label: "Predictions", icon: TrendingUp },
  { href: "/analytics", label: "Analytics", icon: BarChart3 },
  { href: "/evaluation", label: "Evaluation", icon: Gauge },
  { href: "/methodology", label: "Methodology", icon: BookOpen },
  { href: "/reports", label: "Reports", icon: FileText },
];

export const ADMIN_NAV: NavItem[] = [{ href: "/login", label: "Sign in", icon: LogIn }];

/** Bottom tab bar shows the first 5 plus "More". */
export const TAB_COUNT = 5;

export const isActive = (pathname: string, href: string) => pathname === href || pathname.startsWith(href + "/");
