import Link from "next/link";

import type { Person } from "@/lib/types";

type PersonTableProps = {
  people: Person[];
};

const trackLabels: Record<string, string> = {
  foundation_theory: "基础理论",
  frontier_model: "大模型前沿",
  ai_product_strategy: "AI 产品与战略",
  ai_engineering_agent: "AI 工程与 Agent",
  ai_for_science: "AI for Science",
  robotics_embodied_ai: "机器人/具身智能",
  startup_investment: "创业与投资",
  community_signal: "社区信号"
};

const tagLabels: Record<string, string> = {
  career_growth: "职业成长",
  product_judgment: "产品判断",
  technical_judgment: "技术判断",
  startup_judgment: "创业判断",
  research_mindset: "科研思维",
  engineering_workflow: "工程工作流",
  industry_strategy: "产业趋势"
};

const regionLabels: Record<string, string> = {
  global: "全球",
  china: "中国",
  chinese_origin_global: "华人/全球",
  community: "社区"
};

export function PersonTable({ people }: PersonTableProps) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Name</th>
            <th>Organization</th>
            <th>Role</th>
            <th>Learning track</th>
            <th>Learning tags</th>
            <th>Region</th>
            <th>Verified</th>
            <th>Tier</th>
            <th>Tracking keywords</th>
          </tr>
        </thead>
        <tbody>
          {people.map((person) => (
            <tr key={person.id}>
              <td>
                <Link href={`/signals?person_id=${person.id}`} aria-label={`View viewpoints from ${person.name}`}>
                  <strong>{person.name}</strong>
                </Link>
              </td>
              <td>{person.organization}</td>
              <td>
                <a href={person.role_source_url} target="_blank" rel="noreferrer">
                  {person.role_title}
                </a>
              </td>
              <td>{trackLabels[person.primary_track] ?? person.primary_track}</td>
              <td>{(person.learning_tags ?? []).map((tag) => tagLabels[tag] ?? tag).join(", ")}</td>
              <td>{regionLabels[person.region] ?? person.region}</td>
              <td>{new Date(person.last_verified_at).toLocaleDateString()}</td>
              <td>{person.tier}</td>
              <td>{(person.tracking_keywords ?? []).join(", ")}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
