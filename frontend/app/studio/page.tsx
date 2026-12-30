"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import {
  ArrowLeft,
  Download,
  Copy,
  RefreshCw,
  Loader2,
  Check,
  ExternalLink,
  ZoomIn,
  ZoomOut,
} from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useStudioStore } from "@/lib/store";
import {
  fetchContributions,
  fetchThemes,
  generateSvg,
  getMarkdownSnippet,
  publicSvgUrl,
  type ThemeMeta,
} from "@/lib/api";
import { cn } from "@/lib/utils";

const VIZ_TYPES = [
  { id: "calendar", label: "Calendar" },
  { id: "compact", label: "Compact" },
  { id: "pixel", label: "Pixel" },
  { id: "bars", label: "Bars" },
  { id: "circular", label: "Circular" },
  { id: "timeline", label: "Timeline" },
];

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
  const [copied, setCopied] = useState(false);
  const [markdown, setMarkdown] = useState("");

  // Load themes
  useEffect(() => {
    fetchThemes()
      .then(setThemes)
      .catch(() => toast.error("Failed to load themes"));
  }, []);

  // Regenerate SVG when config or contributions change
  const regenerate = useCallback(async () => {
    if (!contributions?.days?.length) return;
    try {
      const overrides: Record<string, unknown> = {};
      if (config.primary) overrides.primary = config.primary;
      if (config.secondary) overrides.secondary = config.secondary;
      if (config.bg) overrides.bg = config.bg;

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

  // Update markdown when relevant
  useEffect(() => {
    if (!contributions?.username) return;
    getMarkdownSnippet(contributions.username, config.theme_id, config.visualization_type)
      .then((r) => setMarkdown(r.markdown))
      .catch(() => {});
  }, [contributions?.username, config.theme_id, config.visualization_type]);

  async function handleFetch(refresh = false) {
    const u = (inputUser || username).trim().replace(/^@/, "");
    if (!u) {
      toast.error("Enter a GitHub username");
      return;
    }
    setLoading(true);
    setError(null);
    setUsername(u);
    try {
      const data = await fetchContributions(u, 1, refresh);
      setContributions(data);
      toast.success(`Loaded ${data.total_contributions.toLocaleString()} contributions`);
    } catch (e) {
      const msg = e instanceof Error ? e.message : "Failed to fetch";
      setError(msg);
      toast.error(msg);
    } finally {
      setLoading(false);
    }
  }

  function handleCopyMarkdown() {
    navigator.clipboard.writeText(markdown);
    setCopied(true);
    toast.success("Markdown copied");
    setTimeout(() => setCopied(false), 2000);
  }

  function handleDownloadSvg() {
    if (!svg) return;
    const blob = new Blob([svg], { type: "image/svg+xml" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${contributions?.username || "gitch"}-heatmap.svg`;
    a.click();
    URL.revokeObjectURL(url);
  }

  const embedUrl = contributions?.username
    ? publicSvgUrl(contributions.username, config.theme_id, config.visualization_type)
    : "";

  return (
    <div className="min-h-screen flex flex-col">
      {/* Top bar */}
      <header className="border-b border-border/60 bg-card/40 backdrop-blur sticky top-0 z-40">
        <div className="flex items-center justify-between px-4 h-12 gap-4">
          <div className="flex items-center gap-3">
            <Link href="/" className="flex items-center gap-2 text-sm text-muted-foreground hover:text-foreground transition-colors">
              <ArrowLeft className="h-4 w-4" />
              <span className="hidden sm:inline">Gitch</span>
            </Link>
            <div className="h-4 w-px bg-border" />
            <span className="text-sm font-medium">Studio</span>
          </div>
          <div className="flex items-center gap-2 flex-1 max-w-md">
            <Input
              placeholder="GitHub username"
              value={inputUser}
              onChange={(e) => setInputUser(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && handleFetch()}
              className="h-8 text-sm"
            />
            <Button size="sm" onClick={() => handleFetch()} disabled={loading}>
              {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : "Load"}
            </Button>
            {contributions && (
              <Button size="sm" variant="ghost" onClick={() => handleFetch(true)} disabled={loading} title="Refresh">
                <RefreshCw className="h-3.5 w-3.5" />
              </Button>
            )}
          </div>
          <div className="text-xs text-muted-foreground hidden md:block">
            {contributions && (
              <span>
                {contributions.total_contributions.toLocaleString()} contributions
                {contributions.cached ? " · cached" : ""}
              </span>
            )}
          </div>
        </div>
      </header>

      <div className="flex-1 flex overflow-hidden">
        {/* Left sidebar */}
        <aside className="w-64 border-r border-border/60 bg-card/30 overflow-y-auto shrink-0 hidden md:block">
          <div className="p-4 space-y-6">
            {/* Themes */}
            <section>
              <h3 className="text-xs font-semibold uppercase tracking-wider text-muted-foreground mb-3">
                Theme
              </h3>
              <div className="space-y-1.5 max-h-64 overflow-y-auto pr-1">
                {themes.map((t) => (
                  <button
                    key={t.id}
                    onClick={() => updateConfig({ theme_id: t.id })}
                    className={cn(
                      "w-full flex items-center gap-2.5 rounded-md px-2 py-1.5 text-left text-sm transition-colors",
                      config.theme_id === t.id
                        ? "bg-primary/15 text-primary"
                        : "hover:bg-accent text-muted-foreground hover:text-foreground"
                    )}
                  >
                    <div className="flex gap-0.5 shrink-0">
                      {t.preview_colors.levels.slice(0, 4).map((c, i) => (
                        <div key={i} className="h-3 w-3 rounded-sm" style={{ backgroundColor: c }} />
                      ))}
                    </div>
                    <span className="truncate">{t.name}</span>
                  </button>
                ))}
              </div>
            </section>

            {/* Visualization type */}
            <section>
              <h3 className="text-xs font-semibold uppercase tracking-wider text-muted-foreground mb-3">
                Visualization
              </h3>
              <div className="grid grid-cols-2 gap-1.5">
                {VIZ_TYPES.map((v) => (
                  <button
                    key={v.id}
                    onClick={() => updateConfig({ visualization_type: v.id })}
                    className={cn(
                      "rounded-md px-2 py-1.5 text-xs font-medium transition-colors",
                      config.visualization_type === v.id
                        ? "bg-primary/15 text-primary"
                        : "bg-secondary/50 text-muted-foreground hover:text-foreground"
                    )}
                  >
                    {v.label}
                  </button>
                ))}
              </div>
            </section>

            {/* Grid settings */}
            <section>
              <h3 className="text-xs font-semibold uppercase tracking-wider text-muted-foreground mb-3">
                Grid
              </h3>
              <div className="space-y-3">
                <div>
                  <Label className="text-xs text-muted-foreground">Cell size · {config.cell_size}px</Label>
                  <input
                    type="range"
                    min={6}
                    max={20}
                    value={config.cell_size}
                    onChange={(e) => updateConfig({ cell_size: Number(e.target.value) })}
                    className="w-full accent-primary mt-1"
                  />
                </div>
                <div>
                  <Label className="text-xs text-muted-foreground">Gap · {config.cell_gap}px</Label>
                  <input
                    type="range"
                    min={0}
                    max={8}
                    value={config.cell_gap}
                    onChange={(e) => updateConfig({ cell_gap: Number(e.target.value) })}
                    className="w-full accent-primary mt-1"
                  />
                </div>
                <div>
                  <Label className="text-xs text-muted-foreground">Radius · {config.cell_radius}px</Label>
                  <input
                    type="range"
                    min={0}
                    max={10}
                    value={config.cell_radius}
                    onChange={(e) => updateConfig({ cell_radius: Number(e.target.value) })}
                    className="w-full accent-primary mt-1"
                  />
                </div>
              </div>
            </section>

            {/* Display toggles */}
            <section>
              <h3 className="text-xs font-semibold uppercase tracking-wider text-muted-foreground mb-3">
                Display
              </h3>
              <div className="space-y-2">
                {(
                  [
                    ["show_month_labels", "Month labels"],
                    ["show_weekday_labels", "Weekday labels"],
                    ["show_legend", "Legend"],
                    ["show_total", "Total count"],
                    ["show_year", "Year"],
                  ] as const
                ).map(([key, label]) => (
                  <label key={key} className="flex items-center justify-between text-sm cursor-pointer">
                    <span className="text-muted-foreground">{label}</span>
                    <input
                      type="checkbox"
                      checked={config[key]}
                      onChange={(e) => updateConfig({ [key]: e.target.checked })}
                      className="accent-primary h-3.5 w-3.5"
                    />
                  </label>
                ))}
              </div>
            </section>
          </div>
        </aside>

        {/* Center preview */}
        <main className="flex-1 flex flex-col min-w-0 studio-grid">
          <div className="flex items-center justify-between px-4 py-2 border-b border-border/40 bg-background/50">
            <div className="flex items-center gap-2">
              <span className="text-xs text-muted-foreground">Preview</span>
              <div className="flex rounded-md border border-border overflow-hidden">
                {(["dark", "light", "transparent"] as const).map((bg) => (
                  <button
                    key={bg}
                    onClick={() => setPreviewBg(bg)}
                    className={cn(
                      "px-2.5 py-1 text-xs capitalize transition-colors",
                      previewBg === bg ? "bg-accent text-foreground" : "text-muted-foreground hover:text-foreground"
                    )}
                  >
                    {bg}
                  </button>
                ))}
              </div>
            </div>
            <div className="flex items-center gap-1">
              <Button size="icon" variant="ghost" className="h-7 w-7" onClick={() => setZoom(Math.max(0.5, zoom - 0.1))}>
                <ZoomOut className="h-3.5 w-3.5" />
              </Button>
              <span className="text-xs text-muted-foreground w-10 text-center">{Math.round(zoom * 100)}%</span>
              <Button size="icon" variant="ghost" className="h-7 w-7" onClick={() => setZoom(Math.min(2, zoom + 0.1))}>
                <ZoomIn className="h-3.5 w-3.5" />
              </Button>
            </div>
          </div>

          <div
            className={cn(
              "flex-1 flex items-center justify-center p-8 overflow-auto",
              previewBg === "dark" && "bg-[#0d1117]",
              previewBg === "light" && "bg-[#f6f8fa]",
              previewBg === "transparent" && "bg-transparent"
            )}
          >
            {loading && (
              <div className="flex flex-col items-center gap-3 text-muted-foreground">
                <Loader2 className="h-8 w-8 animate-spin" />
                <p className="text-sm">Fetching contributions…</p>
              </div>
            )}
            {!loading && !svg && !error && (
              <div className="text-center max-w-sm">
                <p className="text-muted-foreground text-sm mb-4">
                  Enter a GitHub username above to load contribution data and start designing.
                </p>
                <p className="text-xs text-muted-foreground/70">
                  Tip: try <button className="underline hover:text-foreground" onClick={() => { setInputUser("octocat"); }}>octocat</button>
                </p>
              </div>
            )}
            {error && (
              <div className="text-center text-red-400 text-sm max-w-md">
                <p className="font-medium mb-1">Could not load contributions</p>
                <p className="text-red-400/80">{error}</p>
                <p className="mt-3 text-xs text-muted-foreground">
                  Note: a GitHub personal access token improves rate limits. Set GITHUB_TOKEN on the backend.
                </p>
              </div>
            )}
            {svg && !loading && (
              <div
                style={{ transform: `scale(${zoom})`, transformOrigin: "center" }}
                className="transition-transform"
                dangerouslySetInnerHTML={{ __html: svg }}
              />
            )}
          </div>
        </main>

        {/* Right panel — export */}
        <aside className="w-72 border-l border-border/60 bg-card/30 overflow-y-auto shrink-0 hidden lg:block">
          <div className="p-4 space-y-5">
            <section>
              <h3 className="text-xs font-semibold uppercase tracking-wider text-muted-foreground mb-3">
                Export
              </h3>
              <div className="space-y-2">
                <Button
                  variant="outline"
                  className="w-full justify-start"
                  disabled={!svg}
                  onClick={handleDownloadSvg}
                >
                  <Download className="h-4 w-4" />
                  Download SVG
                </Button>
                <Button
                  variant="outline"
                  className="w-full justify-start"
                  disabled={!markdown}
                  onClick={handleCopyMarkdown}
                >
                  {copied ? <Check className="h-4 w-4 text-primary" /> : <Copy className="h-4 w-4" />}
                  Copy Markdown
                </Button>
              </div>
            </section>

            {markdown && (
              <section>
                <h3 className="text-xs font-semibold uppercase tracking-wider text-muted-foreground mb-2">
                  Markdown snippet
                </h3>
                <pre className="rounded-md bg-background border border-border p-2.5 text-[11px] leading-relaxed overflow-x-auto text-muted-foreground whitespace-pre-wrap break-all">
                  {markdown}
                </pre>
              </section>
            )}

            {embedUrl && (
              <section>
                <h3 className="text-xs font-semibold uppercase tracking-wider text-muted-foreground mb-2">
                  Public SVG URL
                </h3>
                <div className="flex gap-1">
                  <Input readOnly value={embedUrl} className="text-[11px] h-8 font-mono" />
                  <Button
                    size="icon"
                    variant="outline"
                    className="h-8 w-8 shrink-0"
                    onClick={() => {
                      navigator.clipboard.writeText(embedUrl);
                      toast.success("URL copied");
                    }}
                  >
                    <Copy className="h-3.5 w-3.5" />
                  </Button>
                </div>
                <a
                  href={embedUrl}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="mt-2 inline-flex items-center gap-1 text-xs text-primary hover:underline"
                >
                  Open in new tab <ExternalLink className="h-3 w-3" />
                </a>
              </section>
            )}

            <section className="pt-2 border-t border-border/50">
              <p className="text-[11px] text-muted-foreground leading-relaxed">
                The public SVG endpoint refreshes contribution data automatically (cached ~1h).
                Drop the Markdown into your GitHub README for a live heatmap.
              </p>
            </section>
          </div>
        </aside>
      </div>
    </div>
  );
}
