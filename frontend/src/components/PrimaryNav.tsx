"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { getCurrentUser } from "@/lib/api";

const publicNavItems = [
  { href: "/", label: "首页" },
  { href: "/signals", label: "观点信号" },
  { href: "/people", label: "领袖智库" }
];

const privateNavItems = [
  { href: "/", label: "首页" },
  { href: "/signals", label: "观点信号" },
  { href: "/ai-ros", label: "我的知识库" },
  { href: "/reports/daily", label: "我的每日简报" },
  { href: "/ideas", label: "Idea 对比" },
  { href: "/people", label: "领袖智库" },
  { href: "/admin", label: "后台管理", adminOnly: true }
];

function isActivePath(pathname: string, href: string): boolean {
  return href === "/" ? pathname === "/" : pathname === href || pathname.startsWith(`${href}/`);
}

export function PrimaryNav() {
  const pathname = usePathname();
  const [isLoggedIn, setIsLoggedIn] = useState(false);
  const [isAdmin, setIsAdmin] = useState(false);

  useEffect(() => {
    async function syncLoginState() {
      const token = localStorage.getItem("ai_signals_token") ?? "";
      setIsLoggedIn(Boolean(token));
      if (!token) {
        setIsAdmin(false);
        return;
      }
      const user = await getCurrentUser(token);
      setIsAdmin(Boolean(user?.is_admin));
    }

    syncLoginState();
    window.addEventListener("storage", syncLoginState);
    window.addEventListener("user-profile-updated", syncLoginState);
    window.addEventListener("user-auth-changed", syncLoginState);
    return () => {
      window.removeEventListener("storage", syncLoginState);
      window.removeEventListener("user-profile-updated", syncLoginState);
      window.removeEventListener("user-auth-changed", syncLoginState);
    };
  }, []);

  const navItems = isLoggedIn ? privateNavItems.filter((item) => !item.adminOnly || isAdmin) : publicNavItems;

  return (
    <nav className="primary-nav" aria-label="Primary navigation">
      {navItems.map((item) => {
        const isActive = isActivePath(pathname, item.href);
        return (
          <Link key={item.href} href={item.href} aria-current={isActive ? "page" : undefined}>
            <span>{item.label}</span>
          </Link>
        );
      })}
    </nav>
  );
}
