"use client";

type ReviewIndustryFilterOption = {
  label: string;
  value: string;
  count: number;
};

type ReviewSignalKindFilterOption = ReviewIndustryFilterOption;

type ReviewIndustryFilterProps = {
  activeIndustry: string;
  activeSignalKind: string;
  activePlatform?: string;
  label: string;
  options: ReviewIndustryFilterOption[];
  signalKindLabel: string;
  signalKindOptions: ReviewIndustryFilterOption[];
  platformLabel?: string;
  platformOptions?: ReviewIndustryFilterOption[];
};

export function ReviewIndustryFilter({
  activeIndustry,
  activeSignalKind,
  activePlatform = "",
  label,
  options,
  signalKindLabel,
  signalKindOptions,
  platformLabel = "来源分类",
  platformOptions = []
}: ReviewIndustryFilterProps) {
  return (
    <form className="review-filter-bar" action="/review">
      <label>
        <span>{label}</span>
        <select
          name="industry"
          defaultValue={activeIndustry}
          onChange={(event) => {
            event.currentTarget.form?.requestSubmit();
          }}
        >
          {options.map((option) => (
            <option key={option.value || "all"} value={option.value}>
              {option.label} ({option.count})
            </option>
          ))}
        </select>
      </label>
      <label>
        <span>{signalKindLabel}</span>
        <select
          name="signal_kind"
          defaultValue={activeSignalKind}
          onChange={(event) => {
            event.currentTarget.form?.requestSubmit();
          }}
        >
          {signalKindOptions.map((option) => (
            <option key={option.value || "all"} value={option.value}>
              {option.label} ({option.count})
            </option>
          ))}
        </select>
      </label>
      {platformOptions.length > 0 ? (
        <label>
          <span>{platformLabel}</span>
          <select
            name="platform"
            defaultValue={activePlatform}
            onChange={(event) => {
              event.currentTarget.form?.requestSubmit();
            }}
          >
            {platformOptions.map((option) => (
              <option key={option.value || "all"} value={option.value}>
                {option.label} ({option.count})
              </option>
            ))}
          </select>
        </label>
      ) : null}
    </form>
  );
}
