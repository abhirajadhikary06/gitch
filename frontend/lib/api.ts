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
  show_hud: boolean;
  show_header: boolean;
  animate: boolean;
  tagline?: string;
  orientation: "horizontal" | "vertical";
  primary?: string;
  secondary?: string;
  bg?: string;
  show_glow?: boolean;
  glow_color?: string;
  glow_blur?: number;
};

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_URL}${path}`, {
    credentials: "include",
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
  refresh = false,
  includePrivate = false
): Promise<ContributionData> {
  const q = new URLSearchParams({ years: String(years) });
  if (refresh) q.set("refresh", "true");
  if (includePrivate) q.set("include_private", "true");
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

export async function exportSvgToPng(
  svg: string,
  scale = 2,
  filename = "gitch-heatmap"
): Promise<Blob> {
  const res = await fetch(`${API_URL}/api/v1/exports/png`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ svg, scale, filename }),
  });
  if (!res.ok) {
    let msg = `PNG export failed: ${res.status}`;
    try {
      const data = await res.json();
      if (data?.error) msg = data.error;
    } catch {
      // ignore non-JSON error body
    }
    throw new Error(msg);
  }
  return res.blob();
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

export function buildSvgQueryParams(
  config: DesignConfig,
  years = 1
): Record<string, string> {
  const p: Record<string, string> = {};
  if (years > 1) p.years = String(years);
  if (config.cell_size !== 12) p.cell_size = String(config.cell_size);
  if (config.cell_gap !== 3) p.cell_gap = String(config.cell_gap);
  if (config.cell_radius !== 2) p.cell_radius = String(config.cell_radius);
  if (!config.show_month_labels) p.show_month_labels = "0";
  if (!config.show_weekday_labels) p.show_weekday_labels = "0";
  if (!config.show_legend) p.show_legend = "0";
  if (!config.show_total) p.show_total = "0";
  if (config.show_year) p.show_year = "1";
  if (!config.show_hud) p.show_hud = "0";
  if (config.show_header) p.show_header = "1";
  if (config.show_header && config.tagline?.trim()) p.tagline = config.tagline.trim();
  if (config.animate) p.animate = "1";
  if (config.primary) p.primary = config.primary;
  if (config.secondary) p.secondary = config.secondary;
  if (config.bg) p.bg = config.bg;
  if (config.show_glow !== undefined) p.show_glow = config.show_glow ? "1" : "0";
  if (config.glow_color) p.glow_color = config.glow_color;
  if (config.glow_blur !== undefined) p.glow_blur = String(config.glow_blur);
  return p;
}

export function publicBadgeUrl(
  username: string,
  kind: "rank" | "streak" | "peak" | "weekend" | "consistency" | "total" = "rank",
  theme = "classic"
): string {
  const q = new URLSearchParams({ kind, theme });
  return `${API_URL}/heatmap/${encodeURIComponent(username)}/badge.svg?${q}`;
}

export function publicLanguagesCardUrl(
  username: string,
  theme = "classic"
): string {
  const q = new URLSearchParams({ theme });
  return `${API_URL}/heatmap/${encodeURIComponent(username)}/languages.svg?${q}`;
}

export type SavedDesign = {
  id: number;
  public_id: string;
  github_username: string;
  name: string;
  description?: string | null;
  theme_id: string;
  visualization_type: string;
  config: Partial<DesignConfig>;
  is_public: boolean;
  view_count: number;
  created_at: string | null;
  updated_at: string | null;
  embed_url: string;
};

export async function fetchDesigns(username?: string): Promise<SavedDesign[]> {
  const q = username ? `?username=${encodeURIComponent(username)}` : "";
  const data = await request<{ designs: SavedDesign[] }>(`/api/v1/designs${q}`);
  return data.designs;
}

export async function fetchDesignById(publicId: string): Promise<SavedDesign> {
  const data = await request<{ design: SavedDesign }>(
    `/api/v1/designs/${encodeURIComponent(publicId)}`
  );
  return data.design;
}

const DESIGN_TOKENS_KEY = "gitch:design_tokens";

function readDesignTokens(): Record<string, string> {
  if (typeof window === "undefined") return {};
  try {
    return JSON.parse(window.localStorage.getItem(DESIGN_TOKENS_KEY) || "{}");
  } catch {
    return {};
  }
}

export function getDesignToken(publicId: string): string | undefined {
  return readDesignTokens()[publicId];
}

function saveDesignToken(publicId: string, token: string) {
  if (typeof window === "undefined") return;
  const tokens = readDesignTokens();
  tokens[publicId] = token;
  window.localStorage.setItem(DESIGN_TOKENS_KEY, JSON.stringify(tokens));
}

function removeDesignToken(publicId: string) {
  if (typeof window === "undefined") return;
  const tokens = readDesignTokens();
  delete tokens[publicId];
  window.localStorage.setItem(DESIGN_TOKENS_KEY, JSON.stringify(tokens));
}

export async function createDesign(payload: {
  github_username: string;
  name: string;
  description?: string;
  theme_id: string;
  visualization_type: string;
  config: DesignConfig;
  is_public?: boolean;
}): Promise<SavedDesign> {
  const data = await request<{ design: SavedDesign; edit_token?: string }>(
    "/api/v1/designs",
    {
      method: "POST",
      body: JSON.stringify(payload),
    }
  );
  if (data.edit_token) {
    saveDesignToken(data.design.public_id, data.edit_token);
  }
  return data.design;
}

export async function updateDesign(
  publicId: string,
  payload: Partial<{
    name: string;
    description: string;
    theme_id: string;
    visualization_type: string;
    config: DesignConfig;
    is_public: boolean;
  }>
): Promise<SavedDesign> {
  const token = getDesignToken(publicId);
  const data = await request<{ design: SavedDesign }>(
    `/api/v1/designs/${encodeURIComponent(publicId)}`,
    {
      method: "PATCH",
      headers: token ? { "X-Design-Token": token } : undefined,
      body: JSON.stringify(payload),
    }
  );
  return data.design;
}

export async function deleteDesign(publicId: string): Promise<void> {
  const token = getDesignToken(publicId);
  await request<{ ok: boolean }>(
    `/api/v1/designs/${encodeURIComponent(publicId)}`,
    {
      method: "DELETE",
      headers: token ? { "X-Design-Token": token } : undefined,
    }
  );
  removeDesignToken(publicId);
}

export type AuthUser = {
  id?: number;
  login: string;
  name?: string;
  avatar_url?: string;
  profile_url?: string;
  has_private_scope?: boolean;
};

export type AuthStatus = {
  configured: boolean;
  authenticated: boolean;
  user: AuthUser | null;
};

export async function fetchAuthStatus(): Promise<AuthStatus> {
  return request<AuthStatus>("/api/v1/auth/status");
}

export async function logoutAuth(): Promise<void> {
  await request<{ ok: boolean }>("/api/v1/auth/logout", { method: "POST" });
}

export function githubLoginUrl(includePrivate = false): string {
  return `${API_URL}/api/v1/auth/github/login${includePrivate ? "?private=1" : ""}`;
}
