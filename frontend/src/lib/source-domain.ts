export function sourceDomainFromUrl(value: string): string {
  if (!value) return "unknown source";
  try {
    const lower = value.toLowerCase();
    if (
      lower.includes("ycombinator.com") ||
      lower.includes("hnrss.org") ||
      lower.includes("hackernews")
    ) {
      return "Hacker News";
    }
    if (lower.includes("github.com")) {
      return "GitHub";
    }
    if (lower.includes("arxiv.org")) {
      return "ArXiv";
    }
    if (lower.includes("news.google.com")) {
      return "Google News";
    }
    if (lower.includes("youtube.com") || lower.includes("youtu.be")) {
      return "YouTube";
    }
    if (lower.includes("reddit.com")) {
      return "Reddit";
    }
    const hostname = new URL(value).hostname.replace(/^www\./, "");
    return hostname || "unknown source";
  } catch {
    return "unknown source";
  }
}
