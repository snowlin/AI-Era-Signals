import { PersonalDailyReportClient } from "@/components/PersonalDailyReportClient";

export default function DailyReportPage() {
  return (
    <>
      <section className="page-heading">
        <div>
          <p className="kicker">个人每日简报</p>
          <h1>根据你的保存和待筛选候选信号生成今日复盘。</h1>
        </div>
        <p>
          每日简报属于个人工作台，不再作为公共一级导航展示。登录后会按你的知识库和候选信号生成。
        </p>
      </section>
      <PersonalDailyReportClient />
    </>
  );
}
