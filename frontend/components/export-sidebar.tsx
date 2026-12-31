"use client";

import { useState } from "react";
import {
  Check,
  ChevronDown,
  Code2,
  Copy,
  Download,
  ExternalLink,
  Info,
  Link2,
  PanelRightClose,
  PanelRightOpen,
  Share2,
} from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { cn } from "@/lib/utils";

type SectionKey = "actions" | "markdown" | "url";

interface ExportSidebarProps {
  svg: string | null;
  username?: string;
  markdown: string;
  embedUrl: string;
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
  markdown,
  embedUrl,
}: ExportSidebarProps) {
  const [collapsed, setCollapsed] = useState(false);
  const [copiedMd, setCopiedMd] = useState(false);
  const [copiedUrl, setCopiedUrl] = useState(false);
  const [openSections, setOpenSections] = useState<Record<SectionKey, boolean>>({
    actions: true,
    markdown: true,
    url: true,
  });

  function toggleSection(key: SectionKey) {
    setOpenSections((prev) => ({ ...prev, [key]: !prev[key] }));
  }

  function jumpToSection(key: SectionKey) {
    setCollapsed(false);
    setOpenSections((prev) => ({ ...prev, [key]: true }));
  }

  function handleDownloadSvg() {
    if (!svg) return;
    const blob = new Blob([svg], { type: "image/svg+xml" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${username || "gitch"}-heatmap.svg`;
    a.click();
    URL.revokeObjectURL(url);
    toast.success("SVG downloaded");
  }

  function handleCopyMarkdown() {
    if (!markdown) return;
    navigator.clipboard.writeText(markdown);
    setCopiedMd(true);
    toast.success("Markdown copied");
    setTimeout(() => setCopiedMd(false), 2000);
  }

  function handleCopyUrl() {
    if (!embedUrl) return;
    navigator.clipboard.writeText(embedUrl);
    setCopiedUrl(true);
    toast.success("URL copied");
    setTimeout(() => setCopiedUrl(false), 2000);
  }

  if (collapsed) {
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

  return (
    <aside className="hidden lg:flex w-72 shrink-0 flex-col border-l border-border/60 bg-card/30 backdrop-blur-sm transition-all duration-200">
      {/* Sidebar header */}
      <div className="flex items-center justify-between border-b border-border/50 px-4 py-2.5">
        <span className="text-sm font-semibold tracking-tight">Export</span>
        <button
          type="button"
          onClick={() => setCollapsed(true)}
          title="Collapse export panel"
          className="flex h-7 w-7 items-center justify-center rounded-lg text-muted-foreground hover:bg-accent hover:text-foreground transition-colors"
        >
          <PanelRightClose className="h-4 w-4" />
        </button>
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

        {/* Markdown snippet */}
        <PanelSection
          title="Markdown"
          icon={Code2}
          open={openSections.markdown}
          onToggle={() => toggleSection("markdown")}
          action={
            markdown ? (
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
            <pre className="rounded-lg border border-border/60 bg-secondary/40 p-2.5 font-mono text-[11px] leading-relaxed text-muted-foreground whitespace-pre-wrap break-all max-h-40 overflow-y-auto">
              {markdown}
            </pre>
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
    </aside>
  );
}
