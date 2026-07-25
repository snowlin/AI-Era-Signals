import { revalidatePath } from "next/cache";

import { DataSourceStatus } from "@/components/DataSourceStatus";
import { ResonanceReviewPanel } from "@/components/ResonanceReviewPanel";
import { ReviewActions } from "@/components/ReviewActions";
import type { ReviewActionState } from "@/components/ReviewActions";
import { ReviewIndustryFilter } from "@/components/ReviewIndustryFilter";
import { ViewpointCard } from "@/components/ViewpointCard";
import { getReviewQueueWithMeta, regenerateViewpointCard, reviewViewpointCard } from "@/lib/api";
import type { ReviewStatus } from "@/lib/api";
import { inferIndustryCategory, industryOptions, parseIndustryCategory } from "@/lib/industry";
import { signalKindOptions, parseSignalKind } from "@/lib/signal-kind";

import { sourceDomainFromUrl } from "@/lib/source-domain";

type ReviewPageProps = {
  searchParams?: Promise<Record<string, string | string[] | undefined>>;
};

function firstParam(value: string | string[] | undefined): string {
  return Array.isArray(value) ? value[0] ?? "" : value ?? "";
}

async function reviewAction(_previousState: ReviewActionState, formData: FormData): Promise<ReviewActionState> {
  "use server";

  const viewpointId = Number(formData.get("viewpoint_id"));
  const reviewStatus = formData.get("review_status") as ReviewStatus | "deleted";
  const reviewNote = String(formData.get("review_note") ?? "");
  try {
    const card = await reviewViewpointCard(viewpointId, reviewStatus, reviewNote);
    revalidatePath("/review");
    revalidatePath("/signals");
    revalidatePath("/people");
    revalidatePath("/ai-ros");
    revalidatePath("/");
    revalidatePath("/reports/daily");
    return {
      status: "success",
      message: null,
      viewpointId: card?.id ?? viewpointId
    };
  } catch (error) {
    return {
      status: "error",
      message: error instanceof Error ? error.message : "Review request failed.",
      viewpointId
    };
  }
}

async function regenerateAction(formData: FormData): Promise<void> {
  "use server";

  const viewpointId = Number(formData.get("viewpoint_id"));
  try {
    await regenerateViewpointCard(viewpointId);
    revalidatePath("/review");
    revalidatePath("/signals");
    revalidatePath("/people");
    revalidatePath("/ai-ros");
    revalidatePath("/");
    revalidatePath("/reports/daily");
  } catch (error) {
    console.error("Regenerate failed:", error);
  }
}

export default async function ReviewPage({ searchParams }: ReviewPageProps) {
  const params = (await searchParams) ?? {};
  const activeIndustry = parseIndustryCategory(firstParam(params.industry));
  const activeSignalKind = parseSignalKind(firstParam(params.signal_kind));
  const activePlatform = firstParam(params.platform);
  const cardsResult = await getReviewQueueWithMeta();
  const allCards = cardsResult.data;

  const platformFilteredCards = activePlatform
    ? allCards.filter((card) => sourceDomainFromUrl(card.source_url) === activePlatform)
    : allCards;

  const industryFilteredCards = activeIndustry
    ? platformFilteredCards.filter((card) => inferIndustryCategory(card).value === activeIndustry)
    : platformFilteredCards;

  const cards = activeSignalKind
    ? industryFilteredCards.filter((card) => card.signal_kind === activeSignalKind)
    : industryFilteredCards;

  function industryCount(value: string): number {
    if (!value) {
      return allCards.length;
    }
    return allCards.filter((card) => inferIndustryCategory(card).value === value).length;
  }
  const industryFilterOptions = industryOptions.map((option) => ({
    ...option,
    count: industryCount(option.value)
  }));

  function signalKindCount(value: string): number {
    if (!value) {
      return allCards.length;
    }
    return allCards.filter((card) => card.signal_kind === value).length;
  }
  const signalKindFilterOptions = signalKindOptions.map((option) => ({
    ...option,
    count: signalKindCount(option.value)
  }));

  const uniquePlatforms = Array.from(
    new Set(allCards.map((card) => sourceDomainFromUrl(card.source_url)))
  ).filter(Boolean).sort();

  function platformCount(domain: string): number {
    if (!domain) {
      return allCards.length;
    }
    return allCards.filter((card) => sourceDomainFromUrl(card.source_url) === domain).length;
  }

  const platformFilterOptions = [
    { label: "全部来源", value: "", count: allCards.length },
    ...uniquePlatforms.map((domain) => ({
      label: domain,
      value: domain,
      count: platformCount(domain)
    }))
  ];

  return (
    <>
      <section className="page-heading">
        <div>
          <p className="kicker">Review Candidate Signals</p>
          <h1>审核候选信号，决定是否进入 AI-ROS。</h1>
        </div>
        <p>
          先核对来源事实，再看 AI-ROS 审核判断，最后留下人工备注并选择保存、待核对或跳过。
        </p>
      </section>
      <DataSourceStatus
        apiBaseUrl={cardsResult.apiBaseUrl}
        backendStatus={cardsResult.backendStatus}
        sourceMode={cardsResult.sourceMode}
      />
      <ReviewIndustryFilter
        activeIndustry={activeIndustry}
        activePlatform={activePlatform}
        activeSignalKind={activeSignalKind}
        label="行业分类"
        options={industryFilterOptions}
        platformLabel="来源分类"
        platformOptions={platformFilterOptions}
        signalKindLabel="信号类型"
        signalKindOptions={signalKindFilterOptions}
      />
      <section className="stack">
        {cards.length > 0 ? (
          cards.map((card) => (
            <div className="review-signal-card" key={card.id}>
              <section className="review-source-section" aria-label="Source signal">
                <ViewpointCard card={card} variant="reviewCompact" />
              </section>
              <section className="review-judgment-section" aria-label="AI-ROS judgment">
                <ResonanceReviewPanel card={card} onRegenerateAction={regenerateAction} />
              </section>
              <ReviewActions
                action={reviewAction}
                reviewNote={card.review_note}
                sourceUrl={card.source_url}
                viewpointId={card.id}
              />
            </div>
          ))
        ) : (
          <p className="empty-state">No pending review cards match this industry filter.</p>
        )}
      </section>
    </>
  );
}
