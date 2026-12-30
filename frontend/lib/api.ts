const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:5000";

export type ContributionDay = {
  date: string;
  count: number;
  level?: number;
};

export type ContributionData = {
  username: string;
  name?: string;
  avatar_url?: string;
  total_contributions: number;
  from_date?: string;
  to_date?: string;
  days: ContributionDay[];
  cached?: boolean;
  fetched_at?: string;
};

export type ThemeMeta = {
  id: string;
  name: string;
  description: string;
  category: string;
  preview_colors: {
    bg: string;
    empty: string;
    levels: string[];
    accent: string;
  };
};

export type DesignConfig = {
  theme_id: string;
  visualization_type: string;
  cell_size: number;
  cell_gap: number;
  cell_radius: number;
  show_month_labels: boolean;
  show_weekday_labels: boolean;
  show_legend: boolean;
  show_total: boolean;
  show_year: boolean;
  orientation: "horizontal" | "vertical";
  primary?: string;
  secondary?: string;
  bg?: string;
};

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_URL}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers || {}),
    },
  });
  const data = await res.json();
  if (!res.ok || data.ok === false) {
    throw new Error(data.error || `Request failed: ${res.status}`);
  }
  return data;
}

export async function fetchContributions(
  username: string,
  years = 1,
  refresh = false
): Promise<ContributionData> {
  const q = new URLSearchParams({ years: String(years) });
  if (refresh) q.set("refresh", "true");
  const data = await request<{ data: ContributionData }>(
    `/api/v1/contributions/${encodeURIComponent(username)}?${q}`
  );
  return data.data;
}

export async function fetchThemes(): Promise<ThemeMeta[]> {
  const data = await request<{ themes: ThemeMeta[] }>("/api/v1/themes");
  return data.themes;
}

export async function generateSvg(
  days: ContributionDay[],
  themeId: string,
  vizType: string,
  options: Record<string, unknown>,
  overrides?: Record<string, unknown>
): Promise<string> {
  const data = await request<{ svg: string }>("/api/v1/heatmaps/generate", {
    method: "POST",
    body: JSON.stringify({
      days,
      theme_id: themeId,
      visualization_type: vizType,
      options,
      theme_overrides: overrides,
    }),
  });
  return data.svg;
}

export async function getMarkdownSnippet(
  username: string,
  theme: string,
  type = "calendar"
): Promise<{ markdown: string; url: string; html: string }> {
  const q = new URLSearchParams({ username, theme, type });
  return request(`/api/v1/exports/markdown?${q}`);
}

export function publicSvgUrl(
  username: string,
  theme = "classic",
  type = "calendar",
  extra?: Record<string, string>
): string {
  const q = new URLSearchParams({ theme, type, ...extra });
  return `${API_URL}/heatmap/${encodeURIComponent(username)}.svg?${q}`;
}
