"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import {
  AlertCircle,
  ArrowLeft,
  ArrowRight,
  AtSign,
  Award,
  Code2,
  Copy,
  Gamepad2,
  Grid,
  LayoutGrid,
  Loader2,
  LogIn,
  LogOut,
  Moon,
  RefreshCw,
  RotateCcw,
  Share2,
  SlidersHorizontal,
  Sparkles,
  Sun,
  ZoomIn,
  ZoomOut,
} from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { StudioSidebar } from "@/components/studio-sidebar";
import { ExportSidebar } from "@/components/export-sidebar";
import { ThemeGameArcade } from "@/components/theme-game-arcade";
import { GitchLogo } from "@/components/gitch-logo";
import { useStudioStore } from "@/lib/store";
import {
  buildSvgQueryParams,
  fetchAuthStatus,
  fetchContributions,
  fetchThemes,
  generateSvg,
  githubLoginUrl,
  logoutAuth,
  publicBadgeUrl,
  publicLanguagesCardUrl,
  publicSvgUrl,
  type AuthStatus,
  type SavedDesign,
  type ThemeMeta,
} from "@/lib/api";
import { cn } from "@/lib/utils";

export default function StudioPage() {
  const {
    username,
    setUsername,
    contributions,
    setContributions,
    loading,
    setLoading,
    error,
    setError,
    svg,
    setSvg,
    config,
    updateConfig,
    previewBg,
    setPreviewBg,
    zoom,
    setZoom,
  } = useStudioStore();

  const [themes, setThemes] = useState<ThemeMeta[]>([]);
  const [inputUser, setInputUser] = useState("");
  const [years, setYears] = useState(1);
  const [markdown, setMarkdown] = useState("");
  const [mobileLeftOpen, setMobileLeftOpen] = useState(false);
  const [mobileRightOpen, setMobileRightOpen] = useState(false);
  const [arcadeOpen, setArcadeOpen] = useState(false);
  const [canvasTab, setCanvasTab] = useState<"heatmap" | "badges" | "languages">("heatmap");
  const [auth, setAuth] = useState<AuthStatus | null>(null);
  const [includePrivate, setIncludePrivate] = useState(false);

  useEffect(() => {
    fetchAuthStatus()
      .then(setAuth)
      .catch(() => {});
  }, []);

  async function handleLogout() {
    try {
      await logoutAuth();
      setAuth((prev) =>
        prev ? { ...prev, authenticated: false, user: null } : null
      );
      toast.success("Signed out");
    } catch {
      toast.error("Failed to sign out");
    }
  }

  // Load themes
  useEffect(() => {
    fetchThemes()
      .then(setThemes)
      .catch(() => toast.error("Failed to load themes"));
  }, []);

  // Honor deep links from /gallery, /design/[public_id], and shared theme preset URLs
  useEffect(() => {
    if (typeof window === "undefined") return;
    const params = new URLSearchParams(window.location.search);
    const paramUser = params.get("user")?.trim().replace(/^@/, "");
    const paramTheme = params.get("theme")?.trim();
    const paramType = params.get("type")?.trim();
    const paramPrimary = params.get("primary")?.trim();
    const paramSecondary = params.get("secondary")?.trim();
    const paramBg = params.get("bg")?.trim();
    const paramGlow = params.get("show_glow");
    const paramGlowColor = params.get("glow_color")?.trim();
    const paramGlowBlur = params.get("glow_blur");
    const patch: Record<string, unknown> = {};
    if (paramTheme) patch.theme_id = paramTheme;
    if (paramType) patch.visualization_type = paramType;
    if (paramPrimary) patch.primary = paramPrimary;
    if (paramSecondary) patch.secondary = paramSecondary;
    if (paramBg) patch.bg = paramBg;
    if (paramGlow !== null) patch.show_glow = paramGlow === "1" || paramGlow === "true";
    if (paramGlowColor) patch.glow_color = paramGlowColor;
    if (paramGlowBlur !== null && !Number.isNaN(Number(paramGlowBlur))) {
      patch.glow_blur = Number(paramGlowBlur);
    }
    if (Object.keys(patch).length > 0) {
      updateConfig(patch);
    }
    if (paramUser) {
      handleFetch(false, paramUser);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Regenerate SVG when config or contributions change
  const regenerate = useCallback(async () => {
    if (!contributions?.days?.length) return;
    try {
      const overrides: Record<string, unknown> = {};
      if (config.primary) overrides.primary = config.primary;
      if (config.secondary) overrides.secondary = config.secondary;
      if (config.bg) overrides.bg = config.bg;
      if (config.show_glow !== undefined) overrides.show_glow = config.show_glow;
      if (config.glow_color) overrides.glow_color = config.glow_color;
      if (config.glow_blur !== undefined) overrides.glow_blur = config.glow_blur;

      const result = await generateSvg(
        contributions.days,
        config.theme_id,
        config.visualization_type,
        {
          cell_size: config.cell_size,
          cell_gap: config.cell_gap,
          cell_radius: config.cell_radius,
          show_month_labels: config.show_month_labels,
          show_weekday_labels: config.show_weekday_labels,
          show_legend: config.show_legend,
          show_total: config.show_total,
          show_year: config.show_year,
          show_hud: config.show_hud,
          show_header: config.show_header,
          animate: config.animate,
          tagline: config.tagline,
          avatar_url: contributions.avatar_url,
          orientation: config.orientation,
          username: contributions.username,
        },
        overrides
      );
      setSvg(result);
    } catch (e) {
      console.error(e);
      toast.error("Failed to generate heatmap");
    }
  }, [contributions, config, setSvg]);

  useEffect(() => {
    regenerate();
  }, [regenerate]);

  async function handleFetch(refresh = false, overrideUser?: string, overrideYears?: number) {
    const u = (overrideUser ?? (inputUser || username)).trim().replace(/^@/, "");
    const targetYears = overrideYears ?? years;
    if (!u) {
      toast.error("Enter a GitHub username");
      return;
    }
    if (overrideUser) {
      setInputUser(u);
    }
    setLoading(true);
    setError(null);
    setUsername(u);
    try {
      const data = await fetchContributions(u, targetYears, refresh, includePrivate);
      setContributions(data);
      toast.success(
        `Loaded ${data.total_contributions.toLocaleString()} contributions (${targetYears}y)`
      );
    } catch (e) {
      const msg = e instanceof Error ? e.message : "Failed to fetch";
      setError(msg);
      toast.error(msg);
    } finally {
      setLoading(false);
    }
  }

  function handleYearsChange(nextYears: number) {
    setYears(nextYears);
    if (contributions?.username) {
      handleFetch(false, contributions.username, nextYears);
    }
  }

  // Auto-upgrade to 2Y when switching into YoY compare mode
  useEffect(() => {
    if (config.visualization_type === "compare" && years < 2) {
      setYears(2);
      if (contributions?.username) {
        handleFetch(false, contributions.username, 2);
      }
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [config.visualization_type]);

  function handleLoadDesign(design: SavedDesign) {
    updateConfig({
      ...(design.config || {}),
      theme_id: design.theme_id,
      visualization_type: design.visualization_type,
    });
    if (design.github_username && design.github_username !== contributions?.username) {
      handleFetch(false, design.github_username);
    }
  }

  const extraParams = buildSvgQueryParams(config, years);
  const embedUrl = contributions?.username
    ? publicSvgUrl(
        contributions.username,
        config.theme_id,
        config.visualization_type,
        extraParams
      )
    : "";

  // Keep markdown snippet 100% synced with all active Studio options
  useEffect(() => {
    if (!contributions?.username || !embedUrl) {
      setMarkdown("");
      return;
    }
    const origin =
      typeof window !== "undefined" ? window.location.origin : "http://localhost:3000";
    setMarkdown(
      `[![${contributions.username}'s GitHub contributions](${embedUrl})](${origin})`
    );
  }, [contributions?.username, embedUrl]);

  const activeTheme = themes.find((t) => t.id === config.theme_id);

  return (
    <div className="h-screen flex flex-col overflow-hidden bg-background">
      {/* Top navigation bar */}
      <header className="relative z-40 shrink-0 border-b border-border/60 bg-card/50 backdrop-blur-md">
        <div className="flex h-14 items-center justify-between gap-4 px-4">
          {/* Brand & breadcrumb */}
          <div className="flex items-center gap-2.5 shrink-0">
            <Link
              href="/"
              className="group flex items-center gap-2 rounded-lg px-2 py-1 text-sm font-semibold text-foreground hover:bg-accent/60 transition-colors"
            >
              <ArrowLeft className="h-4 w-4 text-muted-foreground group-hover:text-foreground transition-colors" />
              <span className="hidden sm:inline-flex items-center gap-1.5">
                <GitchLogo size={22} />
                gitch
              </span>
            </Link>
            <span className="text-border">/</span>
            <span className="rounded-md bg-primary/10 px-2 py-0.5 text-xs font-medium text-primary border border-primary/20">
              Studio
            </span>
            <Link
              href="/gallery"
              className="hidden lg:inline-flex items-center rounded-md px-2 py-1 text-xs font-medium text-muted-foreground hover:bg-accent/60 hover:text-foreground transition-colors"
            >
              Gallery
            </Link>
          </div>

          {/* Search input */}
          <div className="flex flex-1 max-w-md items-center gap-2">
            <div className="relative flex-1">
              <AtSign className="pointer-events-none absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-muted-foreground" />
              <Input
                placeholder="GitHub username"
                value={inputUser}
                onChange={(e) => setInputUser(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && handleFetch()}
                className="h-9 rounded-lg border-border/60 bg-secondary/40 pl-8 pr-3 text-sm focus-visible:ring-primary/50"
              />
            </div>
            <div className="hidden sm:inline-flex items-center rounded-lg border border-border/60 bg-secondary/40 p-0.5 shrink-0" title="Year range">
              {[1, 2, 3, 5].map((y) => (
                <button
                  key={y}
                  type="button"
                  disabled={loading}
                  onClick={() => handleYearsChange(y)}
                  className={cn(
                    "h-7 rounded-md px-2 text-xs font-medium transition-colors",
                    years === y
                      ? "bg-background text-foreground shadow-sm"
                      : "text-muted-foreground hover:text-foreground"
                  )}
                >
                  {y}Y
                </button>
              ))}
            </div>
            <Button
              size="icon"
              className="h-9 w-9 shrink-0 rounded-lg shadow-sm"
              onClick={() => handleFetch()}
              disabled={loading}
              title="Load contributions"
              aria-label="Load contributions"
            >
              {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <ArrowRight className="h-4 w-4" />}
            </Button>
            {contributions && (
              <Button
                size="icon"
                variant="outline"
                className="h-9 w-9 shrink-0 rounded-lg border-border/60 bg-secondary/30 hover:bg-accent/70"
                onClick={() => handleFetch(true)}
                disabled={loading}
                title="Refresh contributions"
              >
                <RefreshCw className={cn("h-3.5 w-3.5", loading && "animate-spin")} />
              </Button>
            )}
          </div>

          {/* Loaded profile status & GitHub account */}
          <div className="hidden md:flex items-center justify-end gap-2 shrink-0">
            {contributions && (
              <div className="flex items-center gap-2 rounded-full border border-border/60 bg-secondary/40 px-3 py-1 text-xs">
                <span className="h-2 w-2 rounded-full bg-primary" />
                <span className="font-medium text-foreground">
                  {contributions.total_contributions.toLocaleString()}
                </span>
                <span className="text-muted-foreground">contribs</span>
                {contributions.cached && (
                  <span className="rounded bg-background/70 px-1.5 py-0.5 text-[10px] text-muted-foreground">
                    cached
                  </span>
                )}
              </div>
            )}
            {auth?.authenticated && auth.user ? (
              <div className="flex items-center gap-1.5 rounded-full border border-border/60 bg-secondary/40 pl-1 pr-1.5 py-0.5 text-xs">
                {auth.user.avatar_url && (
                  // eslint-disable-next-line @next/next/no-img-element
                  <img
                    src={auth.user.avatar_url}
                    alt={auth.user.login}
                    className="h-5 w-5 rounded-full"
                  />
                )}
                <span className="font-medium text-foreground">@{auth.user.login}</span>
                {auth.user.has_private_scope ? (
                  <button
                    type="button"
                    onClick={() => {
                      const next = !includePrivate;
                      setIncludePrivate(next);
                      const loaded = contributions?.username;
                      if (loaded && loaded.toLowerCase() === auth.user?.login.toLowerCase()) {
                        handleFetch(true, loaded, years);
                      }
                    }}
                    title="Toggle private contributions"
                    className={cn(
                      "rounded-full px-2 py-0.5 text-[10px] font-medium transition-colors",
                      includePrivate
                        ? "bg-primary/20 text-primary"
                        : "text-muted-foreground hover:text-foreground"
                    )}
                  >
                    {includePrivate ? "Private ON" : "Public only"}
                  </button>
                ) : (
                  <a
                    href={githubLoginUrl(true)}
                    title="Grant repo scope to include private contributions"
                    className="rounded-full px-1.5 py-0.5 text-[10px] text-muted-foreground hover:text-primary transition-colors"
                  >
                    +Private
                  </a>
                )}
                <button
                  type="button"
                  onClick={handleLogout}
                  title="Sign out"
                  className="flex h-5 w-5 items-center justify-center rounded-full text-muted-foreground hover:bg-accent hover:text-foreground transition-colors"
                >
                  <LogOut className="h-3 w-3" />
                </button>
              </div>
            ) : auth?.configured ? (
              <a
                href={githubLoginUrl(false)}
                className="inline-flex h-8 items-center gap-1.5 rounded-full border border-border/60 bg-secondary/40 px-3 text-xs font-medium text-foreground hover:border-primary/50 hover:bg-primary/10 hover:text-primary transition-colors"
              >
                <LogIn className="h-3.5 w-3.5" />
                Sign in
              </a>
            ) : !contributions ? (
              <span className="text-xs text-muted-foreground/70">No profile loaded</span>
            ) : null}
          </div>
        </div>
      </header>

      <div className="flex-1 flex overflow-hidden">
        {/* Left panel — customize */}
        <StudioSidebar
          themes={themes}
          config={config}
          updateConfig={updateConfig}
          mobileOpen={mobileLeftOpen}
          onMobileClose={() => setMobileLeftOpen(false)}
        />

        {/* Center canvas */}
        <main className="flex-1 flex flex-col min-w-0 studio-grid relative">
          {/* Canvas toolbar */}
          <div className="flex items-center justify-between gap-2 border-b border-border/50 bg-background/60 backdrop-blur-sm px-3 sm:px-4 py-2">
            {/* Mobile drawer toggle + surface switcher */}
            <div className="flex items-center gap-2">
              <Button
                size="icon"
                variant="outline"
                className="md:hidden h-7 w-7 rounded-md border-border/60"
                onClick={() => setMobileLeftOpen(true)}
                title="Customize"
                aria-label="Open customize panel"
              >
                <SlidersHorizontal className="h-3.5 w-3.5" />
              </Button>
              <span className="hidden sm:inline text-[11px] font-medium uppercase tracking-wider text-muted-foreground">
                Canvas
              </span>
              <div className="inline-flex items-center rounded-lg border border-border/60 bg-secondary/40 p-0.5">
                {(
                  [
                    ["dark", Moon, "Dark"],
                    ["light", Sun, "Light"],
                    ["transparent", Grid, "Transparent"],
                  ] as const
                ).map(([bg, Icon, label]) => (
                  <button
                    key={bg}
                    type="button"
                    onClick={() => setPreviewBg(bg)}
                    className={cn(
                      "flex items-center gap-1.5 rounded-md px-2.5 py-1 text-xs font-medium transition-all",
                      previewBg === bg
                        ? "bg-background text-foreground shadow-sm"
                        : "text-muted-foreground hover:text-foreground"
                    )}
                  >
                    <Icon className="h-3 w-3" />
                    <span className="hidden sm:inline">{label}</span>
                  </button>
                ))}
              </div>
            </div>

            {/* Center canvas tab switcher */}
            <div className="inline-flex items-center rounded-lg border border-border/60 bg-secondary/40 p-0.5">
              {(
                [
                  ["heatmap", LayoutGrid, "Heatmap"],
                  ["badges", Award, "Badges"],
                  ["languages", Code2, "Languages"],
                ] as const
              ).map(([tab, Icon, label]) => (
                <button
                  key={tab}
                  type="button"
                  onClick={() => setCanvasTab(tab)}
                  className={cn(
                    "flex items-center gap-1.5 rounded-md px-2.5 py-1 text-xs font-medium transition-all",
                    canvasTab === tab
                      ? "bg-background text-foreground shadow-sm"
                      : "text-muted-foreground hover:text-foreground"
                  )}
                >
                  <Icon className="h-3 w-3" />
                  <span className="hidden sm:inline">{label}</span>
                </button>
              ))}
            </div>

            {/* Zoom controls + Play button + mobile export toggle */}
            <div className="flex items-center gap-1.5">
              <Button
                size="sm"
                variant="outline"
                className="h-8 gap-1.5 rounded-lg border-primary/40 bg-primary/10 px-2.5 text-xs font-semibold text-primary hover:bg-primary/20"
                onClick={() => setArcadeOpen(true)}
                title="Play this theme's mini-game"
              >
                <Gamepad2 className="h-3.5 w-3.5" />
                <span className="hidden sm:inline">Play</span>
              </Button>
              <div className="inline-flex items-center rounded-lg border border-border/60 bg-secondary/40 p-0.5">
                <Button
                  size="icon"
                  variant="ghost"
                  className="h-7 w-7 rounded-md"
                  onClick={() => setZoom(Math.max(0.5, Number((zoom - 0.1).toFixed(1))))}
                  title="Zoom out"
                >
                  <ZoomOut className="h-3.5 w-3.5" />
                </Button>
                <button
                  type="button"
                  onClick={() => setZoom(1)}
                  title="Reset zoom"
                  className="w-12 text-center font-mono text-xs text-muted-foreground hover:text-foreground transition-colors"
                >
                  {Math.round(zoom * 100)}%
                </button>
                <Button
                  size="icon"
                  variant="ghost"
                  className="h-7 w-7 rounded-md"
                  onClick={() => setZoom(Math.min(2, Number((zoom + 0.1).toFixed(1))))}
                  title="Zoom in"
                >
                  <ZoomIn className="h-3.5 w-3.5" />
                </Button>
              </div>
              <Button
                size="icon"
                variant="outline"
                className="lg:hidden h-7 w-7 rounded-md border-border/60"
                onClick={() => setMobileRightOpen(true)}
                title="Export"
                aria-label="Open export panel"
              >
                <Share2 className="h-3.5 w-3.5" />
              </Button>
            </div>
          </div>

          {/* Preview stage */}
          <div
            className={cn(
              "relative flex-1 flex items-center justify-center p-8 overflow-auto transition-colors duration-200",
              previewBg === "dark" && "bg-[#0d1117]",
              previewBg === "light" && "bg-[#f6f8fa]",
              previewBg === "transparent" && "bg-transparent"
            )}
          >
            {/* Subtle ambient backdrop glow */}
            {svg && !loading && previewBg !== "light" && (
              <div
                className="pointer-events-none absolute inset-0 opacity-25"
                style={{
                  background: `radial-gradient(600px circle at 50% 50%, ${activeTheme?.preview_colors.accent || "#39d353"}33, transparent 70%)`,
                }}
              />
            )}

            {loading && (
              <div className="flex flex-col items-center gap-3 rounded-2xl border border-border/60 bg-card/70 px-8 py-7 backdrop-blur-md shadow-xl">
                <Loader2 className="h-7 w-7 animate-spin text-primary" />
                <div className="text-center">
                  <p className="text-sm font-medium text-foreground">Fetching contributions…</p>
                  <p className="text-xs text-muted-foreground mt-0.5">
                    Pulling activity for @{inputUser || username}
                  </p>
                </div>
              </div>
            )}

            {!loading && !svg && !error && (
              <div className="max-w-md w-full rounded-2xl border border-border/60 bg-card/60 p-8 text-center backdrop-blur-md shadow-xl">
                <div className="mx-auto mb-4 flex h-12 w-12 items-center justify-center rounded-xl border border-primary/25 bg-primary/10 text-primary">
                  <Sparkles className="h-6 w-6" />
                </div>
                <h2 className="text-base font-semibold text-foreground">
                  Start designing your heatmap
                </h2>
                <p className="mt-1.5 text-sm text-muted-foreground leading-relaxed">
                  Enter any GitHub username above to load their contribution graph and customize it live.
                </p>
                <div className="mt-5 flex flex-wrap items-center justify-center gap-2">
                  <span className="text-xs text-muted-foreground/80">Try:</span>
                  {["torvalds", "octocat", "gaearon"].map((sample) => (
                    <button
                      key={sample}
                      type="button"
                      onClick={() => handleFetch(false, sample)}
                      className="rounded-full border border-border/70 bg-secondary/50 px-3 py-1 font-mono text-xs text-foreground hover:border-primary/50 hover:bg-primary/10 hover:text-primary transition-colors"
                    >
                      @{sample}
                    </button>
                  ))}
                </div>
              </div>
            )}

            {error && !loading && (
              <div className="max-w-md w-full rounded-2xl border border-red-500/30 bg-red-950/25 p-6 text-center backdrop-blur-md shadow-xl">
                <div className="mx-auto mb-3 flex h-10 w-10 items-center justify-center rounded-xl bg-red-500/15 text-red-400">
                  <AlertCircle className="h-5 w-5" />
                </div>
                <p className="text-sm font-semibold text-red-300">
                  Could not load contributions
                </p>
                <p className="mt-1 text-xs text-red-300/80 break-words">{error}</p>
                <Button
                  size="sm"
                  variant="outline"
                  className="mt-4 rounded-lg border-red-500/30 text-red-200 hover:bg-red-500/15"
                  onClick={() => handleFetch()}
                >
                  <RotateCcw className="h-3.5 w-3.5" />
                  Try again
                </Button>
                <p className="mt-3 text-[11px] text-muted-foreground">
                  Tip: setting <code className="rounded bg-secondary px-1 py-0.5 font-mono text-[10px]">GITHUB_TOKEN</code> on the backend improves rate limits.
                </p>
              </div>
            )}

            {svg && !loading && canvasTab === "heatmap" && (
              <div
                style={{ transform: `scale(${zoom})`, transformOrigin: "center" }}
                className={cn(
                  "relative overflow-hidden rounded-xl leading-none transition-transform duration-150",
                  previewBg === "dark" && "shadow-2xl ring-1 ring-white/10",
                  previewBg === "light" && "shadow-xl ring-1 ring-black/10",
                  previewBg === "transparent" && "ring-1 ring-border/40"
                )}
                dangerouslySetInnerHTML={{ __html: svg }}
              />
            )}

            {contributions?.username && !loading && canvasTab === "badges" && (
              <div className="relative z-10 w-full max-w-2xl rounded-2xl border border-border/60 bg-card/60 p-6 backdrop-blur-md shadow-xl space-y-4">
                <div className="text-center">
                  <h3 className="text-sm font-semibold text-foreground">
                    Achievement Badges for @{contributions.username}
                  </h3>
                  <p className="text-xs text-muted-foreground mt-0.5">
                    Click any badge to copy its Markdown README snippet
                  </p>
                </div>
                <div className="flex flex-wrap items-center justify-center gap-3">
                  {(
                    [
                      ["rank", "Rank"],
                      ["streak", "Streak"],
                      ["peak", "Peak Day"],
                      ["weekend", "Weekend"],
                      ["consistency", "Active"],
                      ["total", "Commits"],
                    ] as const
                  ).map(([kind, label]) => {
                    const badgeUrl = publicBadgeUrl(
                      contributions.username,
                      kind,
                      config.theme_id
                    );
                    return (
                      <button
                        key={kind}
                        type="button"
                        onClick={() => {
                          navigator.clipboard.writeText(`![${label}](${badgeUrl})`);
                          toast.success(`${label} badge Markdown copied`);
                        }}
                        title={`Copy ${label} badge Markdown`}
                        className="group relative rounded-lg p-1 hover:ring-2 hover:ring-primary/50 transition-all"
                      >
                        {/* eslint-disable-next-line @next/next/no-img-element */}
                        <img src={badgeUrl} alt={`${label} badge`} className="h-7 rounded-lg" />
                      </button>
                    );
                  })}
                </div>
              </div>
            )}

            {contributions?.username && !loading && canvasTab === "languages" && (
              <div className="relative z-10 flex flex-col items-center gap-4">
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img
                  src={publicLanguagesCardUrl(contributions.username, config.theme_id)}
                  alt={`${contributions.username}'s top languages and repositories`}
                  className="max-w-full rounded-2xl shadow-2xl ring-1 ring-white/10"
                />
                <Button
                  size="sm"
                  variant="outline"
                  className="h-8 rounded-lg gap-1.5"
                  onClick={() => {
                    const url = publicLanguagesCardUrl(
                      contributions.username,
                      config.theme_id
                    );
                    navigator.clipboard.writeText(
                      `![${contributions.username}'s Top Languages](${url})`
                    );
                    toast.success("Languages card Markdown copied");
                  }}
                >
                  <Copy className="h-3.5 w-3.5" />
                  Copy Markdown
                </Button>
              </div>
            )}
          </div>
        </main>

        {/* Right panel — export */}
        <ExportSidebar
          svg={svg}
          username={contributions?.username}
          config={config}
          years={years}
          markdown={markdown}
          embedUrl={embedUrl}
          onLoadDesign={handleLoadDesign}
          mobileOpen={mobileRightOpen}
          onMobileClose={() => setMobileRightOpen(false)}
        />
      </div>

      {/* Playable theme mini-game modal */}
      <ThemeGameArcade
        open={arcadeOpen}
        onClose={() => setArcadeOpen(false)}
        theme={activeTheme}
        customPrimary={config.primary}
        contributions={contributions}
      />
    </div>
  );
}
