"use client";

import { useCallback, useEffect, useState } from "react";
import {
  Award,
  Bookmark,
  Check,
  ChevronDown,
  Code2,
  Copy,
  Download,
  ExternalLink,
  ImageDown,
  Info,
  Link2,
  Loader2,
  PanelRightClose,
  PanelRightOpen,
  Save,
  Share2,
  Trash2,
  X,
} from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  buildSvgQueryParams,
  createDesign,
  deleteDesign,
  exportSvgToPng,
  fetchDesigns,
  publicBadgeUrl,
  publicLanguagesCardUrl,
  publicSvgUrl,
  updateDesign,
  type DesignConfig,
  type SavedDesign,
} from "@/lib/api";
import { cn } from "@/lib/utils";

type SectionKey = "actions" | "designs" | "extras" | "markdown" | "url";

interface ExportSidebarProps {
  svg: string | null;
  username?: string;
  config: DesignConfig;
  years?: number;
  markdown: string;
  embedUrl: string;
  onLoadDesign: (design: SavedDesign) => void;
  mobileOpen?: boolean;
  onMobileClose?: () => void;
}

function PanelSection({
  title,
  icon: Icon,
  open,
  onToggle,
  action,
  children,
}: {
  title: string;
  icon: React.ComponentType<{ className?: string }>;
  open: boolean;
  onToggle: () => void;
  action?: React.ReactNode;
  children: React.ReactNode;
}) {
  return (
    <div className="rounded-xl border border-border/60 bg-background/40 overflow-hidden">
      <div className="flex items-center justify-between px-3 py-2.5">
        <button
          type="button"
          onClick={onToggle}
          className="flex flex-1 items-center gap-2 text-left text-xs font-semibold uppercase tracking-wider text-muted-foreground hover:text-foreground transition-colors"
        >
          <Icon className="h-3.5 w-3.5 text-primary/80" />
          <span>{title}</span>
          <ChevronDown
            className={cn(
              "ml-auto h-3.5 w-3.5 transition-transform duration-200",
              !open && "-rotate-90"
            )}
          />
        </button>
        {action && <div className="ml-2">{action}</div>}
      </div>
      {open && <div className="px-3 pb-3 pt-0.5">{children}</div>}
    </div>
  );
}

export function ExportSidebar({
  svg,
  username,
  config,
  years = 1,
  markdown,
  embedUrl,
  onLoadDesign,
  mobileOpen = false,
  onMobileClose,
}: ExportSidebarProps) {
  const [collapsed, setCollapsed] = useState(false);
  const [copiedMd, setCopiedMd] = useState(false);
  const [copiedUrl, setCopiedUrl] = useState(false);
  const [exportingPng, setExportingPng] = useState(false);
  const [snippetMode, setSnippetMode] = useState<"markdown" | "picture">("markdown");
  const [lightTheme, setLightTheme] = useState<"minimal" | "pastel">("minimal");
  const [openSections, setOpenSections] = useState<Record<SectionKey, boolean>>({
    actions: true,
    designs: true,
    extras: false,
    markdown: true,
    url: true,
  });

  // Saved designs state
  const [designs, setDesigns] = useState<SavedDesign[]>([]);
  const [designsLoading, setDesignsLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [designName, setDesignName] = useState("");
  const [activeDesignId, setActiveDesignId] = useState<string | null>(null);

  const loadDesigns = useCallback(async () => {
    setDesignsLoading(true);
    try {
      const list = await fetchDesigns(username || undefined);
      setDesigns(list);
    } catch {
      // Fail softly when backend isn't reachable
    } finally {
      setDesignsLoading(false);
    }
  }, [username]);

  useEffect(() => {
    loadDesigns();
  }, [loadDesigns]);

  async function handleSaveNew() {
    if (!username) {
      toast.error("Load a GitHub profile first");
      return;
    }
    const name = designName.trim() || `${username} — ${config.theme_id}`;
    setSaving(true);
    try {
      const saved = await createDesign({
        github_username: username,
        name,
        theme_id: config.theme_id,
        visualization_type: config.visualization_type,
        config,
      });
      setDesigns((prev) => [saved, ...prev]);
      setActiveDesignId(saved.public_id);
      setDesignName(saved.name);
      toast.success(`Saved "${saved.name}"`);
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Failed to save design");
    } finally {
      setSaving(false);
    }
  }

  async function handleUpdateActive() {
    if (!activeDesignId) return;
    setSaving(true);
    try {
      const updated = await updateDesign(activeDesignId, {
        name: designName.trim() || undefined,
        theme_id: config.theme_id,
        visualization_type: config.visualization_type,
        config,
      });
      setDesigns((prev) =>
        prev.map((d) => (d.public_id === updated.public_id ? updated : d))
      );
      toast.success(`Updated "${updated.name}"`);
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Failed to update design");
    } finally {
      setSaving(false);
    }
  }

  async function handleDelete(d: SavedDesign) {
    try {
      await deleteDesign(d.public_id);
      setDesigns((prev) => prev.filter((item) => item.public_id !== d.public_id));
      if (activeDesignId === d.public_id) {
        setActiveDesignId(null);
      }
      toast.success(`Deleted "${d.name}"`);
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Failed to delete design");
    }
  }

  function handleSelectDesign(d: SavedDesign) {
    setActiveDesignId(d.public_id);
    setDesignName(d.name);
    onLoadDesign(d);
    toast.success(`Loaded "${d.name}"`);
  }

  function toggleSection(key: SectionKey) {
    setOpenSections((prev) => ({ ...prev, [key]: !prev[key] }));
  }

  function jumpToSection(key: SectionKey) {
    setCollapsed(false);
    setOpenSections((prev) => ({ ...prev, [key]: true }));
  }

  function triggerDownload(blob: Blob, filename: string) {
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);
  }

  function handleDownloadSvg() {
    if (!svg) return;
    const blob = new Blob([svg], { type: "image/svg+xml" });
    triggerDownload(blob, `${username || "gitch"}-heatmap.svg`);
    toast.success("SVG downloaded");
  }

  async function rasterizeSvgClient(svgMarkup: string, scale = 2): Promise<Blob> {
    const svgBlob = new Blob([svgMarkup], {
      type: "image/svg+xml;charset=utf-8",
    });
    const url = URL.createObjectURL(svgBlob);
    try {
      const img = await new Promise<HTMLImageElement>((resolve, reject) => {
        const el = new Image();
        el.onload = () => resolve(el);
        el.onerror = () => reject(new Error("Could not rasterize SVG"));
        el.src = url;
      });
      const width = img.naturalWidth || 800;
      const height = img.naturalHeight || 220;
      const canvas = document.createElement("canvas");
      canvas.width = Math.round(width * scale);
      canvas.height = Math.round(height * scale);
      const ctx = canvas.getContext("2d");
      if (!ctx) throw new Error("Canvas context unavailable");
      ctx.scale(scale, scale);
      ctx.drawImage(img, 0, 0, width, height);
      const blob = await new Promise<Blob | null>((resolve) =>
        canvas.toBlob((b) => resolve(b), "image/png")
      );
      if (!blob) throw new Error("Failed to encode PNG");
      return blob;
    } finally {
      URL.revokeObjectURL(url);
    }
  }

  async function handleDownloadPng() {
    if (!svg) return;
    setExportingPng(true);
    const baseName = `${username || "gitch"}-heatmap`;
    try {
      let blob: Blob;
      try {
        blob = await exportSvgToPng(svg, 2, baseName);
      } catch {
        // Fallback to browser 2x canvas rasterization if cairosvg native libs aren't installed
        blob = await rasterizeSvgClient(svg, 2);
      }
      triggerDownload(blob, `${baseName}.png`);
      toast.success("PNG (2x) downloaded");
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Failed to export PNG");
    } finally {
      setExportingPng(false);
    }
  }

  const extraParams = buildSvgQueryParams(config, years);
  const darkUrl = username
    ? publicSvgUrl(username, config.theme_id, config.visualization_type, extraParams)
    : "";
  const lightUrl = username
    ? publicSvgUrl(username, lightTheme, config.visualization_type, extraParams)
    : "";
  const pictureSnippet = username
    ? `<picture>\n  <source media="(prefers-color-scheme: dark)" srcset="${darkUrl}">\n  <source media="(prefers-color-scheme: light)" srcset="${lightUrl}">\n  <img alt="${username}'s GitHub contributions" src="${darkUrl}">\n</picture>`
    : "";
  const activeSnippet = snippetMode === "picture" ? pictureSnippet : markdown;

  function handleCopyMarkdown() {
    if (!activeSnippet) return;
    navigator.clipboard.writeText(activeSnippet);
    setCopiedMd(true);
    toast.success(
      snippetMode === "picture" ? "HTML <picture> snippet copied" : "Markdown copied"
    );
    setTimeout(() => setCopiedMd(false), 2000);
  }

  function handleCopyUrl() {
    if (!embedUrl) return;
    navigator.clipboard.writeText(embedUrl);
    setCopiedUrl(true);
    toast.success("URL copied");
    setTimeout(() => setCopiedUrl(false), 2000);
  }

  if (collapsed && !mobileOpen) {
    return (
      <aside className="hidden lg:flex w-12 shrink-0 flex-col items-center gap-2 border-l border-border/60 bg-card/40 py-3 transition-all duration-200">
        <button
          type="button"
          onClick={() => setCollapsed(false)}
          title="Expand export panel"
          className="flex h-8 w-8 items-center justify-center rounded-lg text-muted-foreground hover:bg-accent hover:text-foreground transition-colors"
        >
          <PanelRightOpen className="h-4 w-4" />
        </button>
        <div className="my-1 h-px w-6 bg-border/60" />
        {(
          [
            ["actions", Share2, "Export actions"],
            ["designs", Bookmark, "Saved designs"],
            ["extras", Award, "Badges & cards"],
            ["markdown", Code2, "Markdown snippet"],
            ["url", Link2, "Public SVG URL"],
          ] as const
        ).map(([key, Icon, label]) => (
          <button
            key={key}
            type="button"
            onClick={() => jumpToSection(key)}
            title={label}
            className="flex h-8 w-8 items-center justify-center rounded-lg text-muted-foreground hover:bg-primary/15 hover:text-primary transition-colors"
          >
            <Icon className="h-4 w-4" />
          </button>
        ))}
        <div className="my-1 h-px w-6 bg-border/60" />
        <button
          type="button"
          onClick={handleDownloadSvg}
          disabled={!svg}
          title="Quick download SVG"
          className="flex h-8 w-8 items-center justify-center rounded-lg text-muted-foreground hover:bg-primary/15 hover:text-primary disabled:opacity-40 disabled:pointer-events-none transition-colors"
        >
          <Download className="h-4 w-4" />
        </button>
      </aside>
    );
  }

  const sidebarBody = (
    <>
      {/* Sidebar header */}
      <div className="flex items-center justify-between border-b border-border/50 px-4 py-2.5">
        <span className="text-sm font-semibold tracking-tight">Export</span>
        {mobileOpen && onMobileClose ? (
          <button
            type="button"
            onClick={onMobileClose}
            title="Close export panel"
            className="lg:hidden flex h-7 w-7 items-center justify-center rounded-lg text-muted-foreground hover:bg-accent hover:text-foreground transition-colors"
          >
            <X className="h-4 w-4" />
          </button>
        ) : (
          <button
            type="button"
            onClick={() => setCollapsed(true)}
            title="Collapse export panel"
            className="flex h-7 w-7 items-center justify-center rounded-lg text-muted-foreground hover:bg-accent hover:text-foreground transition-colors"
          >
            <PanelRightClose className="h-4 w-4" />
          </button>
        )}
      </div>

      {/* Scrollable controls */}
      <div className="flex-1 overflow-y-auto p-3 space-y-3">
        {/* Actions */}
        <PanelSection
          title="Actions"
          icon={Share2}
          open={openSections.actions}
          onToggle={() => toggleSection("actions")}
        >
          <div className="space-y-2">
            <Button
              className="w-full justify-between rounded-lg shadow-sm"
              disabled={!svg}
              onClick={handleDownloadSvg}
            >
              <span className="flex items-center gap-2">
                <Download className="h-4 w-4" />
                Download SVG
              </span>
              <span className="rounded bg-black/20 px-1.5 py-0.5 font-mono text-[10px] uppercase">
                .svg
              </span>
            </Button>

            <Button
              variant="outline"
              className="w-full justify-between rounded-lg border-border/60 bg-secondary/30 hover:bg-accent/70"
              disabled={!svg || exportingPng}
              onClick={handleDownloadPng}
            >
              <span className="flex items-center gap-2">
                {exportingPng ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <ImageDown className="h-4 w-4" />
                )}
                Download PNG (2x)
              </span>
              <span className="rounded bg-secondary px-1.5 py-0.5 font-mono text-[10px] uppercase text-muted-foreground">
                .png
              </span>
            </Button>

            <Button
              variant="outline"
              className="w-full justify-between rounded-lg border-border/60 bg-secondary/30 hover:bg-accent/70"
              disabled={!markdown}
              onClick={handleCopyMarkdown}
            >
              <span className="flex items-center gap-2">
                {copiedMd ? (
                  <Check className="h-4 w-4 text-primary" />
                ) : (
                  <Copy className="h-4 w-4" />
                )}
                {copiedMd ? "Copied!" : "Copy Markdown"}
              </span>
              <span className="rounded bg-secondary px-1.5 py-0.5 font-mono text-[10px] uppercase text-muted-foreground">
                .md
              </span>
            </Button>
          </div>
        </PanelSection>

        {/* Saved designs CRUD */}
        <PanelSection
          title="Saved Designs"
          icon={Bookmark}
          open={openSections.designs}
          onToggle={() => toggleSection("designs")}
        >
          <div className="space-y-2.5">
            <div className="flex gap-1.5">
              <Input
                value={designName}
                onChange={(e) => setDesignName(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && handleSaveNew()}
                placeholder="Design name…"
                className="h-8 rounded-lg border-border/60 bg-secondary/40 text-xs"
              />
              <Button
                size="icon"
                className="h-8 w-8 shrink-0 rounded-lg"
                onClick={handleSaveNew}
                disabled={saving || !username}
                title="Save as new design"
              >
                {saving ? (
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                ) : (
                  <Save className="h-3.5 w-3.5" />
                )}
              </Button>
            </div>

            {activeDesignId && (
              <Button
                size="sm"
                variant="outline"
                className="h-7 w-full rounded-lg border-primary/40 bg-primary/10 text-xs text-primary hover:bg-primary/15"
                onClick={handleUpdateActive}
                disabled={saving}
              >
                Update selected design
              </Button>
            )}

            <div className="max-h-44 space-y-1.5 overflow-y-auto pr-0.5">
              {designsLoading ? (
                <div className="flex items-center justify-center py-3 text-xs text-muted-foreground">
                  <Loader2 className="mr-1.5 h-3.5 w-3.5 animate-spin" />
                  Loading…
                </div>
              ) : designs.length === 0 ? (
                <p className="rounded-lg border border-dashed border-border/60 px-2.5 py-3 text-center text-[11px] text-muted-foreground/80">
                  No saved designs yet.
                </p>
              ) : (
                designs.map((d) => {
                  const isActive = d.public_id === activeDesignId;
                  return (
                    <div
                      key={d.public_id}
                      className={cn(
                        "group flex items-center justify-between gap-2 rounded-lg border px-2.5 py-1.5 transition-colors",
                        isActive
                          ? "border-primary/50 bg-primary/10"
                          : "border-border/50 bg-secondary/25 hover:border-border hover:bg-accent/50"
                      )}
                    >
                      <button
                        type="button"
                        onClick={() => handleSelectDesign(d)}
                        className="min-w-0 flex-1 text-left"
                      >
                        <div className="truncate text-xs font-medium text-foreground">
                          {d.name}
                        </div>
                        <div className="truncate text-[10px] text-muted-foreground">
                          {d.theme_id} · {d.visualization_type}
                        </div>
                      </button>
                      <a
                        href={`/design/${d.public_id}`}
                        target="_blank"
                        rel="noopener noreferrer"
                        title="Open shareable page"
                        className="flex h-6 w-6 shrink-0 items-center justify-center rounded-md text-muted-foreground hover:bg-primary/15 hover:text-primary transition-colors"
                      >
                        <ExternalLink className="h-3 w-3" />
                      </a>
                      <button
                        type="button"
                        onClick={() => handleDelete(d)}
                        title="Delete design"
                        className="flex h-6 w-6 shrink-0 items-center justify-center rounded-md text-muted-foreground hover:bg-red-500/15 hover:text-red-400 transition-colors"
                      >
                        <Trash2 className="h-3 w-3" />
                      </button>
                    </div>
                  );
                })
              )}
            </div>
          </div>
        </PanelSection>

        {/* Badges & Languages companion card */}
        <PanelSection
          title="Badges & Cards"
          icon={Award}
          open={openSections.extras}
          onToggle={() => toggleSection("extras")}
        >
          {username ? (
            <div className="space-y-3">
              <div>
                <div className="mb-1.5 text-[11px] font-medium text-muted-foreground">
                  Achievement badges (click to copy MD)
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {(
                    [
                      ["rank", "Rank"],
                      ["streak", "Streak"],
                      ["peak", "Peak"],
                      ["weekend", "Weekend"],
                      ["consistency", "Active"],
                      ["total", "Commits"],
                    ] as const
                  ).map(([kind, label]) => (
                    <button
                      key={kind}
                      type="button"
                      onClick={() => {
                        const url = publicBadgeUrl(username, kind, config.theme_id);
                        navigator.clipboard.writeText(`![${label}](${url})`);
                        toast.success(`${label} badge Markdown copied`);
                      }}
                      className="inline-flex items-center gap-1 rounded-md border border-border/60 bg-secondary/40 px-2 py-1 text-[11px] text-foreground hover:border-primary/50 hover:bg-primary/10 hover:text-primary transition-colors"
                    >
                      <Copy className="h-2.5 w-2.5" />
                      {label}
                    </button>
                  ))}
                </div>
              </div>

              <div className="h-px bg-border/50" />

              <div className="space-y-1.5">
                <div className="text-[11px] font-medium text-muted-foreground">
                  Top Languages & Repos card
                </div>
                <div className="flex gap-1.5">
                  <Button
                    size="sm"
                    variant="outline"
                    className="h-7 flex-1 rounded-lg border-border/60 bg-secondary/30 text-[11px]"
                    onClick={() => {
                      const url = publicLanguagesCardUrl(username, config.theme_id);
                      navigator.clipboard.writeText(
                        `![${username}'s Top Languages](${url})`
                      );
                      toast.success("Languages card Markdown copied");
                    }}
                  >
                    <Copy className="h-3 w-3" />
                    Copy MD
                  </Button>
                  <a
                    href={publicLanguagesCardUrl(username, config.theme_id)}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex h-7 items-center justify-center rounded-lg border border-primary/30 bg-primary/10 px-2.5 text-[11px] font-medium text-primary hover:bg-primary/20 transition-colors"
                    title="Preview languages card SVG"
                  >
                    <ExternalLink className="h-3 w-3" />
                  </a>
                </div>
              </div>
            </div>
          ) : (
            <p className="rounded-lg border border-dashed border-border/60 px-3 py-4 text-center text-xs text-muted-foreground/80">
              Load a GitHub profile to copy badge and card embeds.
            </p>
          )}
        </PanelSection>

        {/* Markdown / <picture> snippet */}
        <PanelSection
          title="README Embed"
          icon={Code2}
          open={openSections.markdown}
          onToggle={() => toggleSection("markdown")}
          action={
            activeSnippet ? (
              <button
                type="button"
                onClick={handleCopyMarkdown}
                title="Copy snippet"
                className="flex h-6 w-6 items-center justify-center rounded-md text-muted-foreground hover:bg-accent hover:text-foreground transition-colors"
              >
                {copiedMd ? (
                  <Check className="h-3 w-3 text-primary" />
                ) : (
                  <Copy className="h-3 w-3" />
                )}
              </button>
            ) : null
          }
        >
          {markdown ? (
            <div className="space-y-2">
              <div className="inline-flex w-full rounded-lg border border-border/60 bg-secondary/40 p-0.5">
                {(
                  [
                    ["markdown", "Markdown"],
                    ["picture", "<picture>"],
                  ] as const
                ).map(([mode, label]) => (
                  <button
                    key={mode}
                    type="button"
                    onClick={() => setSnippetMode(mode)}
                    className={cn(
                      "flex-1 rounded-md px-2 py-1 text-[11px] font-medium transition-colors",
                      snippetMode === mode
                        ? "bg-background text-foreground shadow-sm"
                        : "text-muted-foreground hover:text-foreground"
                    )}
                  >
                    {label}
                  </button>
                ))}
              </div>

              {snippetMode === "picture" && (
                <div className="flex items-center justify-between gap-2 text-[11px]">
                  <span className="text-muted-foreground">Light theme</span>
                  <div className="inline-flex rounded-md border border-border/60 bg-secondary/30 p-0.5">
                    {(["minimal", "pastel"] as const).map((lt) => (
                      <button
                        key={lt}
                        type="button"
                        onClick={() => setLightTheme(lt)}
                        className={cn(
                          "rounded px-2 py-0.5 capitalize transition-colors",
                          lightTheme === lt
                            ? "bg-primary/20 text-primary font-medium"
                            : "text-muted-foreground hover:text-foreground"
                        )}
                      >
                        {lt}
                      </button>
                    ))}
                  </div>
                </div>
              )}

              <pre className="rounded-lg border border-border/60 bg-secondary/40 p-2.5 font-mono text-[11px] leading-relaxed text-muted-foreground whitespace-pre-wrap break-all max-h-40 overflow-y-auto">
                {activeSnippet}
              </pre>
            </div>
          ) : (
            <p className="rounded-lg border border-dashed border-border/60 px-3 py-4 text-center text-xs text-muted-foreground/80">
              Load a GitHub profile to generate your README snippet.
            </p>
          )}
        </PanelSection>

        {/* Public SVG URL */}
        <PanelSection
          title="Public URL"
          icon={Link2}
          open={openSections.url}
          onToggle={() => toggleSection("url")}
        >
          {embedUrl ? (
            <div className="space-y-2.5">
              <div className="flex gap-1.5">
                <Input
                  readOnly
                  value={embedUrl}
                  className="h-8 rounded-lg border-border/60 bg-secondary/40 font-mono text-[11px]"
                />
                <Button
                  size="icon"
                  variant="outline"
                  className="h-8 w-8 shrink-0 rounded-lg border-border/60 bg-secondary/30 hover:bg-accent/70"
                  onClick={handleCopyUrl}
                  title="Copy URL"
                >
                  {copiedUrl ? (
                    <Check className="h-3.5 w-3.5 text-primary" />
                  ) : (
                    <Copy className="h-3.5 w-3.5" />
                  )}
                </Button>
              </div>
              <a
                href={embedUrl}
                target="_blank"
                rel="noopener noreferrer"
                className="flex w-full items-center justify-center gap-1.5 rounded-lg border border-primary/30 bg-primary/10 px-2.5 py-1.5 text-xs font-medium text-primary hover:bg-primary/15 transition-colors"
              >
                Open live SVG in new tab
                <ExternalLink className="h-3 w-3" />
              </a>
            </div>
          ) : (
            <p className="rounded-lg border border-dashed border-border/60 px-3 py-4 text-center text-xs text-muted-foreground/80">
              Load a GitHub profile to get a shareable URL.
            </p>
          )}
        </PanelSection>

        {/* Info note */}
        <div className="flex gap-2.5 rounded-xl border border-border/50 bg-secondary/25 p-3">
          <Info className="h-3.5 w-3.5 shrink-0 mt-0.5 text-primary/80" />
          <p className="text-[11px] leading-relaxed text-muted-foreground">
            The public SVG endpoint refreshes automatically (cached ~1h). Drop the
            Markdown into your GitHub README for a live heatmap.
          </p>
        </div>
      </div>
    </>
  );

  return (
    <>
      <aside className="hidden lg:flex w-72 shrink-0 flex-col border-l border-border/60 bg-card/30 backdrop-blur-sm transition-all duration-200">
        {sidebarBody}
      </aside>
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex justify-end lg:hidden">
          <div
            className="fixed inset-0 bg-black/60 backdrop-blur-xs"
            onClick={onMobileClose}
          />
          <aside className="relative z-10 flex h-full w-72 max-w-[85vw] flex-col border-l border-border/60 bg-card shadow-2xl">
            {sidebarBody}
          </aside>
        </div>
      )}
    </>
  );
}
