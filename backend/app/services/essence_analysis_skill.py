from __future__ import annotations

from dataclasses import dataclass
import re


@dataclass(frozen=True)
class EssenceInput:
    actor: str
    title_anchor: str
    source_evidence: str
    pattern_tags: list[str]


def build_local_essence_analysis(essence_input: EssenceInput) -> dict[str, object]:
    lowered = essence_input.source_evidence.lower()
    if any(term in lowered for term in ["review", "复核", "evidence", "verify", "trust", "信任"]):
        return {
            "timeless_conclusion_zh": "人会更信任可复核的自动化，而不是无法解释的黑盒替代。",
            "human_nature_zh": "人在高风险协作里需要控制感、责任边界和可追溯证据。",
            "underlying_mechanism_zh": "信任来自可验证过程，而不只来自输出结果。",
            "stability_reason_zh": "无论模型能力如何变化，人对责任、风险和证据的需求都会长期存在。",
            "reuse_scenarios_zh": ["agent 产品设计", "审核工作流", "AI-ROS 决策库"],
        }
    if any(term in lowered for term in ["job", "work", "career", "labor", "岗位", "工作"]):
        return {
            "timeless_conclusion_zh": "技术变化会持续重分配人的任务，但人仍会追求安全感、价值感和可迁移能力。",
            "human_nature_zh": "人在不确定环境里会寻找稳定身份、可控路径和被需要的证据。",
            "underlying_mechanism_zh": "新工具改变任务边界，随后倒逼人重新定义分工、责任和学习重点。",
            "stability_reason_zh": "每一轮重要技术变迁都会重复触发身份焦虑、能力迁移和组织再分工。",
            "reuse_scenarios_zh": ["职业判断", "学习路线设计", "AI-ROS 决策库"],
        }
    return {
        "timeless_conclusion_zh": f"真正值得沉淀的信号，不在于「{essence_input.title_anchor}」本身，而在于它暴露出的稳定行为模式。",
        "human_nature_zh": "人会反复在效率、信任、风险和可控性之间做权衡。",
        "underlying_mechanism_zh": "AI 价值能否成立，取决于它是否进入真实任务、明确责任边界，并形成可复用反馈。",
        "stability_reason_zh": "工具会变化，但人对可靠结果、清晰责任和复用经验的需求长期稳定。",
        "reuse_scenarios_zh": ["产品判断", "技术方案复盘", "AI-ROS 知识库"],
    }


def sanitize_essence_analysis(value: object) -> dict[str, object]:
    if not isinstance(value, dict):
        return {}
    timeless_conclusion = _string_or_empty(value.get("timeless_conclusion_zh"))
    human_nature = _string_or_empty(value.get("human_nature_zh"))
    underlying_mechanism = _string_or_empty(value.get("underlying_mechanism_zh"))
    stability_reason = _string_or_empty(value.get("stability_reason_zh"))
    reuse_scenarios = _string_list(value.get("reuse_scenarios_zh"))
    if not all([timeless_conclusion, human_nature, underlying_mechanism, stability_reason, reuse_scenarios]):
        return {}
    return {
        "timeless_conclusion_zh": timeless_conclusion,
        "human_nature_zh": human_nature,
        "underlying_mechanism_zh": underlying_mechanism,
        "stability_reason_zh": stability_reason,
        "reuse_scenarios_zh": reuse_scenarios[:5],
    }


def _string_or_empty(value: object) -> str:
    if not isinstance(value, str):
        return ""
    return re.sub(r"\s+", " ", value).strip()


def _string_list(value: object) -> list[str]:
    if not isinstance(value, list):
        return []
    items = [_string_or_empty(item) for item in value]
    return [item for item in items if item]

