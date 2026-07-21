"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const navItems = [
  { href: "/signals", label: "Signals" },
  { href: "/ai-ros", label: "AI-ROS" },
  { href: "/ideas", label: "Ideas" },
  { href: "/people", label: "People" },
  { href: "/review", label: "Review" },
  { href: "/reports/daily", label: "Daily" }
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
            {item.label}
          </Link>
        );
      })}
    </nav>
  );
}
