# Essence Analysis Design

## Goal

Add an AI-ROS essence analysis layer that extracts a timeless conclusion from each reliable signal.

## Product Boundary

Essence analysis is not a news summary and not a fact claim. It is an AI-generated interpretation that should be shown as analysis and only generated when source evidence is strong enough.

It should answer:

- What long-lived conclusion does this signal suggest?
- What human nature, incentive, organization, trust, attention, scarcity, competition, or learning mechanism is involved?
- Why is this insight likely to remain useful over time?
- Where can the user reuse this insight inside AI-ROS?

## Data Shape

`essence_analysis` is a JSON object on `ViewpointCard`:

```json
{
  "timeless_conclusion_zh": "长期不变的本质结论",
  "human_nature_zh": "它反映的人性或行为机制",
  "underlying_mechanism_zh": "底层机制",
  "stability_reason_zh": "为什么这个判断不容易过时",
  "reuse_scenarios_zh": ["可复用场景"]
}
```

Empty object `{}` means the system did not generate a reliable essence analysis.

## UI

AI-ROS cards should render a visible section named `本质分析`.

The section appears only when `essence_analysis.timeless_conclusion_zh` is present. It should be near the AI-ROS decision layer because it is part of long-term knowledge deposit.

## AI Boundary

The Thought Agent can generate `essence_analysis`, but only from provided source fields. If evidence is thin or confidence is low, it must return `{}`.

Fallback local rules may generate a conservative draft, marked through existing generation metadata as local or fallback.

