"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import {
  AlertCircle,
  ArrowLeft,
  ArrowUpRight,
  Check,
  Code2,
  Copy,
  Link2,
  Loader2,
  Sparkles,
} from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  fetchDesignById,
  publicSvgUrl,
  type SavedDesign,
} from "@/lib/api";

export default function SharedDesignPage() {
  const params = useParams<{ public_id: string }>();
  const publicId = params?.public_id;

  const [design, setDesign] = useState<SavedDesign | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [copiedMd, setCopiedMd] = useState(false);
  const [copiedUrl, setCopiedUrl] = useState(false);

  useEffect(() => {
    if (!publicId) return;
    setLoading(true);
    setError(null);
    fetchDesignById(publicId)
      .then(setDesign)
      .catch((e) =>
        setError(e instanceof Error ? e.message : "Design not found")
      )
      .finally(() => setLoading(false));
  }, [publicId]);

  const svgUrl = design
    ? publicSvgUrl(
        design.github_username,
        design.theme_id,
        design.visualization_type
      )
    : "";

  const markdown = design
    ? `[![${design.github_username}'s GitHub contributions](${svgUrl})](${
        typeof window !== "undefined" ? window.location.origin : ""
      }/design/${design.public_id})`
    : "";

  function copyText(text: string, which: "md" | "url") {
    if (!text) return;
    navigator.clipboard.writeText(text);
    if (which === "md") {
      setCopiedMd(true);
      toast.success("Markdown copied");
      setTimeout(() => setCopiedMd(false), 2000);
    } else {
      setCopiedUrl(true);
      toast.success("URL copied");
      setTimeout(() => setCopiedUrl(false), 2000);
    }
  }

  return (
    <div className="min-h-screen flex flex-col bg-[#030705] text-foreground">
      {/* Header */}
      <header className="sticky top-0 z-40 border-b border-border/60 bg-card/50 backdrop-blur-md">
        <div className="mx-auto flex h-14 max-w-5xl items-center justify-between gap-4 px-5">
          <div className="flex items-center gap-2.5">
            <Link
              href="/"
              className="flex items-center gap-2 text-sm font-semibold text-foreground hover:text-primary transition-colors"
            >
              <ArrowLeft className="h-4 w-4 text-muted-foreground" />
              <span className="grid h-4 w-4 grid-cols-2 gap-0.5">
                <span className="rounded-[2px] bg-primary/40" />
                <span className="rounded-[2px] bg-primary/70" />
                <span className="rounded-[2px] bg-primary/90" />
                <span className="rounded-[2px] bg-primary" />
              </span>
              gitch
            </Link>
            <span className="text-border">/</span>
            <span className="rounded-md border border-primary/20 bg-primary/10 px-2 py-0.5 text-xs font-medium text-primary">
              Shared Design
            </span>
          </div>

          <Link
            href={
              design
                ? `/studio?user=${encodeURIComponent(design.github_username)}&theme=${encodeURIComponent(design.theme_id)}&type=${encodeURIComponent(design.visualization_type)}`
                : "/studio"
            }
          >
            <Button size="sm" className="h-8 rounded-lg gap-1.5">
              Remix in Studio
              <ArrowUpRight className="h-3.5 w-3.5" />
            </Button>
          </Link>
        </div>
      </header>

      {/* Main Content */}
      <main className="mx-auto flex w-full max-w-5xl flex-1 flex-col items-center justify-center px-5 py-12">
        {loading && (
          <div className="flex flex-col items-center gap-3 rounded-2xl border border-border/60 bg-card/50 px-10 py-8">
            <Loader2 className="h-7 w-7 animate-spin text-primary" />
            <p className="text-sm text-muted-foreground">Loading design…</p>
          </div>
        )}

        {error && !loading && (
          <div className="max-w-md w-full rounded-2xl border border-red-500/30 bg-red-950/20 p-8 text-center">
            <div className="mx-auto mb-3 flex h-10 w-10 items-center justify-center rounded-xl bg-red-500/15 text-red-400">
              <AlertCircle className="h-5 w-5" />
            </div>
            <h1 className="text-base font-semibold text-red-200">
              Design not found
            </h1>
            <p className="mt-1.5 text-xs text-red-300/80">{error}</p>
            <Link href="/studio" className="mt-5 inline-block">
              <Button variant="outline" size="sm" className="rounded-lg">
                Open Studio
              </Button>
            </Link>
          </div>
        )}

        {design && !loading && (
          <div className="w-full space-y-6">
            {/* Title + meta pills */}
            <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
              <div>
                <div className="inline-flex items-center gap-1.5 rounded-full border border-primary/25 bg-primary/10 px-2.5 py-0.5 text-[11px] font-medium text-primary mb-2">
                  <Sparkles className="h-3 w-3" />@{design.github_username}
                </div>
                <h1 className="text-2xl font-bold tracking-tight text-foreground">
                  {design.name}
                </h1>
                {design.description && (
                  <p className="mt-1 text-sm text-muted-foreground">
                    {design.description}
                  </p>
                )}
              </div>

              <div className="flex flex-wrap items-center gap-2 text-xs">
                <span className="rounded-full border border-border/60 bg-secondary/40 px-3 py-1 text-muted-foreground">
                  Theme: <span className="font-medium text-foreground">{design.theme_id}</span>
                </span>
                <span className="rounded-full border border-border/60 bg-secondary/40 px-3 py-1 capitalize text-muted-foreground">
                  {design.visualization_type}
                </span>
              </div>
            </div>

            {/* Live SVG Preview Card */}
            <div className="flex items-center justify-center overflow-auto rounded-2xl border border-border/60 bg-[#0d1117] p-6 shadow-2xl studio-grid">
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img
                src={svgUrl}
                alt={`${design.github_username}'s GitHub contributions`}
                className="max-w-full rounded-xl shadow-lg"
              />
            </div>

            {/* Embed controls */}
            <div className="grid gap-4 md:grid-cols-2">
              <div className="rounded-xl border border-border/60 bg-card/40 p-4 space-y-2.5">
                <div className="flex items-center justify-between">
                  <span className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                    <Code2 className="h-3.5 w-3.5 text-primary/80" />
                    Markdown Snippet
                  </span>
                  <Button
                    size="sm"
                    variant="ghost"
                    className="h-7 px-2 text-xs"
                    onClick={() => copyText(markdown, "md")}
                  >
                    {copiedMd ? (
                      <Check className="h-3.5 w-3.5 text-primary" />
                    ) : (
                      <Copy className="h-3.5 w-3.5" />
                    )}
                    {copiedMd ? "Copied" : "Copy"}
                  </Button>
                </div>
                <pre className="rounded-lg border border-border/60 bg-secondary/40 p-3 font-mono text-[11px] leading-relaxed text-muted-foreground whitespace-pre-wrap break-all">
                  {markdown}
                </pre>
              </div>

              <div className="rounded-xl border border-border/60 bg-card/40 p-4 space-y-2.5">
                <div className="flex items-center justify-between">
                  <span className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                    <Link2 className="h-3.5 w-3.5 text-primary/80" />
                    Public SVG URL
                  </span>
                </div>
                <div className="flex gap-2">
                  <Input
                    readOnly
                    value={svgUrl}
                    className="h-9 rounded-lg border-border/60 bg-secondary/40 font-mono text-[11px]"
                  />
                  <Button
                    size="icon"
                    variant="outline"
                    className="h-9 w-9 shrink-0 rounded-lg border-border/60"
                    onClick={() => copyText(svgUrl, "url")}
                  >
                    {copiedUrl ? (
                      <Check className="h-3.5 w-3.5 text-primary" />
                    ) : (
                      <Copy className="h-3.5 w-3.5" />
                    )}
                  </Button>
                </div>
                <p className="text-[11px] text-muted-foreground">
                  Paste the URL or Markdown directly into your GitHub README for a live, auto-refreshing heatmap.
                </p>
              </div>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
