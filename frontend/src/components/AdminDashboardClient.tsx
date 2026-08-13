"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { DataSourceStatus } from "@/components/DataSourceStatus";
import {
  adminResendVerificationEmail,
  adminSendPasswordResetEmail,
  getAdminOverviewWithMeta,
  getAdminUsersWithMeta,
  getCurrentUser,
  type DataSourceMeta
} from "@/lib/api";
import type { AdminOverview, AdminUserSummary, AuthActionResponse, User } from "@/lib/types";

const emptyMeta: DataSourceMeta = {
  apiBaseUrl: process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000",
  backendStatus: "ok",
  sourceMode: "backend"
};

function formatDate(value: string | null): string {
  if (!value) {
    return "尚无记录";
  }
  return new Intl.DateTimeFormat("zh-CN", {
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit"
  }).format(new Date(value));
}

function formatAccountStatus(user: AdminUserSummary): string {
  if (user.email_verified && user.account_status === "active") {
    return "已验证";
  }
  if (user.account_status === "pending_verification") {
    return "待验证";
  }
  return user.account_status || "未知";
}

function buildActionMessage(response: AuthActionResponse): string {
  const devLink = response.dev_verification_url || response.dev_reset_url;
  return devLink ? `${response.message} 开发模式链接：${devLink}` : response.message;
}

export function AdminDashboardClient() {
  const [token, setToken] = useState("");
  const [user, setUser] = useState<User | null>(null);
  const [overview, setOverview] = useState<AdminOverview | null>(null);
  const [users, setUsers] = useState<AdminUserSummary[]>([]);
  const [dataSource, setDataSource] = useState<DataSourceMeta>(emptyMeta);
  const [isLoading, setIsLoading] = useState(true);
  const [pendingActionUserId, setPendingActionUserId] = useState<number | null>(null);
  const [accountActionMessage, setAccountActionMessage] = useState("");

  useEffect(() => {
    async function loadAdminData() {
      const savedToken = localStorage.getItem("ai_signals_token") ?? "";
      setToken(savedToken);
      if (!savedToken) {
        setIsLoading(false);
        return;
      }
      const currentUser = await getCurrentUser(savedToken);
      setUser(currentUser);
      if (!currentUser?.is_admin) {
        setIsLoading(false);
        return;
      }
      const [overviewResult, usersResult] = await Promise.all([
        getAdminOverviewWithMeta(savedToken),
        getAdminUsersWithMeta(savedToken)
      ]);
      setOverview(overviewResult.data);
      setUsers(usersResult.data);
      setDataSource(overviewResult.backendStatus === "ok" ? usersResult : overviewResult);
      setIsLoading(false);
    }

    loadAdminData();
  }, []);

  async function handleAccountAssistance(
    targetUser: AdminUserSummary,
    action: "verification" | "password_reset"
  ) {
    if (!token) {
      return;
    }
    setPendingActionUserId(targetUser.id);
    setAccountActionMessage("");
    try {
      const response = action === "verification"
        ? await adminResendVerificationEmail(token, targetUser.id)
        : await adminSendPasswordResetEmail(token, targetUser.id);
      setAccountActionMessage(`${targetUser.email}：${buildActionMessage(response)}`);
    } catch (error) {
      setAccountActionMessage(error instanceof Error ? error.message : "账号协助操作失败");
    } finally {
      setPendingActionUserId(null);
    }
  }

  if (isLoading) {
    return <p className="empty-state">正在检查管理员权限并加载后台管理数据...</p>;
  }

  if (!token) {
    return (
      <section className="empty-state">
        <h2>请先登录管理员账号。</h2>
        <p>后台管理包含用户活跃度与全站审核数据，不能在未登录状态下展示。</p>
      </section>
    );
  }

  if (!user?.is_admin) {
    return (
      <section className="empty-state">
        <h2>普通用户无权访问后台管理。</h2>
        <p>你可以继续使用观点信号、我的知识库和个人每日简报。</p>
      </section>
    );
  }

  return (
    <>
      <section className="page-heading">
        <div>
          <p className="kicker">管理员后台 (Admin)</p>
          <h1>查看用户活跃度与全站审核状态。</h1>
        </div>
        <p>第一版后台只做运营视图、审核入口和账号邮件协助，不提供删除、封禁、套餐修改或数据导出。</p>
      </section>

      <DataSourceStatus
        apiBaseUrl={dataSource.apiBaseUrl}
        backendStatus={dataSource.backendStatus}
        sourceMode={dataSource.sourceMode}
      />

      <section className="stats-grid" aria-label="管理员后台总览">
        <article className="stat-card">
          <strong>{overview?.total_users ?? 0}</strong>
          <span>总用户</span>
          <small>已注册账号</small>
        </article>
        <article className="stat-card">
          <strong>{overview?.active_users_7d ?? 0}</strong>
          <span>7 日活跃</span>
          <small>登录或产生使用记录</small>
        </article>
        <article className="stat-card">
          <strong>{overview?.ai_calls_total ?? 0}</strong>
          <span>AI 调用</span>
          <small>usage_events 总数</small>
        </article>
        <article className="stat-card">
          <strong>{overview?.saved_cards_total ?? 0}</strong>
          <span>知识库保存</span>
          <small>个人保存卡片</small>
        </article>
        <article className="stat-card">
          <strong>{overview?.pending_review_cards ?? 0}</strong>
          <span>待审核</span>
          <small>
            <Link href="/admin/review">进入审核队列</Link>
          </small>
        </article>
      </section>

      <section className="stack" aria-label="用户管理">
        <div className="section-heading-row">
          <div>
            <p className="kicker">用户管理</p>
            <h2>用户信息与活跃度</h2>
          </div>
          <Link className="source-check-action" href="/admin/review">
            打开后台审核队列
          </Link>
        </div>
        <div className="page-note" role="status" aria-live="polite">
          {accountActionMessage || "账号协助只发送验证或重置邮件，不在后台直接修改用户密码。"}
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>用户</th>
                <th>套餐</th>
                <th>注册时间</th>
                <th>最近登录</th>
                <th>最近活跃</th>
                <th>邮箱状态</th>
                <th>AI 调用</th>
                <th>保存卡片</th>
                <th>Key</th>
                <th>角色</th>
                <th>账号协助</th>
              </tr>
            </thead>
            <tbody>
              {users.map((item) => (
                <tr key={item.id}>
                  <td>
                    <strong>{item.display_name || item.email.split("@")[0]}</strong>
                    <br />
                    <small>{item.email}</small>
                  </td>
                  <td>{item.plan}</td>
                  <td>{formatDate(item.created_at)}</td>
                  <td>{formatDate(item.last_login_at)}</td>
                  <td>{formatDate(item.last_active_at)}</td>
                  <td>{formatAccountStatus(item)}</td>
                  <td>{item.usage_events_count}</td>
                  <td>{item.saved_cards_count}</td>
                  <td>{item.custom_api_key_set ? "已配置" : "未配置"}</td>
                  <td>{item.is_admin ? "管理员" : "普通用户"}</td>
                  <td>
                    <div className="inline-actions">
                      <button
                        className="ghost-button small"
                        type="button"
                        disabled={item.email_verified || pendingActionUserId === item.id}
                        onClick={() => handleAccountAssistance(item, "verification")}
                      >
                        重发验证邮件
                      </button>
                      <button
                        className="ghost-button small"
                        type="button"
                        disabled={!item.email_verified || pendingActionUserId === item.id}
                        onClick={() => handleAccountAssistance(item, "password_reset")}
                      >
                        发送密码重置邮件
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </>
  );
}
