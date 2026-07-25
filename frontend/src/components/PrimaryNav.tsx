"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const navItems = [
  { href: "/", label: "首页", icon: "🏠" },
  { href: "/signals", label: "Signals", icon: "📡" },
  { href: "/ai-ros", label: "AI-ROS", icon: "🧠" },
  { href: "/ideas", label: "Ideas", icon: "💡" },
  { href: "/people", label: "People", icon: "👤" },
  { href: "/review", label: "Review", icon: "⚖️" },
  { href: "/reports/daily", label: "Daily", icon: "📰" }
];

function isActivePath(pathname: string, href: string): boolean {
  return href === "/" ? pathname === "/" : pathname === href || pathname.startsWith(`${href}/`);
}

export function PrimaryNav() {
  const pathname = usePathname();

  return (
    <nav className="primary-nav" aria-label="Primary navigation">
      {navItems.map((item) => {
        const isActive = isActivePath(pathname, item.href);
        return (
          <Link key={item.href} href={item.href} aria-current={isActive ? "page" : undefined}>
            <span>{item.icon}</span>
            <span>{item.label}</span>
          </Link>
        );
      })}
    </nav>
  );
}
