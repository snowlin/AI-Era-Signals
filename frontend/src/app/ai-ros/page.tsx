import { PersonalKnowledgeBaseClient } from "@/components/PersonalKnowledgeBaseClient";

export default function AiRosPage() {
  return (
    <>
      <section className="page-heading">
        <div>
          <p className="kicker">个人知识库 (Personal Knowledge Base)</p>
          <h1>按你的共鸣点沉淀可复用判断。</h1>
        </div>
        <p>
          同一条公开信号可以被不同用户保存到不同分类。这里展示的是当前登录用户自己的知识资产。
        </p>
      </section>
      <PersonalKnowledgeBaseClient />
    </>
  );
}
