"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import {
  ArrowLeft,
  ArrowUpRight,
  Bookmark,
  ExternalLink,
  Loader2,
  Palette,
  Search,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  fetchDesigns,
  fetchThemes,
  type SavedDesign,
  type ThemeMeta,
} from "@/lib/api";
import { cn } from "@/lib/utils";

// Deterministic miniature heatmap pattern for crisp theme swatch cards
function miniLevel(i: number): number {
  const row = i % 5;
  const col = Math.floor(i / 5);
  const v = Math.sin(col * 0.65 + row * 0.9) + Math.cos(col * 0.35 - row * 0.4);
  const h = ((col * 29 + row * 13) % 9) / 9;
  const s = v * 0.45 + h * 1.1;
  if (s < 0.25) return 0;
  if (s < 0.55) return 1;
  if (s < 0.85) return 2;
  if (s < 1.15) return 3;
  return 4;
}

export default function GalleryPage() {
  const [themes, setThemes] = useState<ThemeMeta[]>([]);
  const [designs, setDesigns] = useState<SavedDesign[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("all");

  useEffect(() => {
    Promise.allSettled([fetchThemes(), fetchDesigns()])
      .then(([tRes, dRes]) => {
        if (tRes.status === "fulfilled") setThemes(tRes.value);
        if (dRes.status === "fulfilled") setDesigns(dRes.value);
      })
      .finally(() => setLoading(false));
  }, []);

  const categories = useMemo(() => {
    const set = new Set<string>();
    themes.forEach((t) => set.add(t.category));
    return ["all", ...Array.from(set).sort()];
  }, [themes]);

  const filteredThemes = useMemo(() => {
    const q = search.trim().toLowerCase();
    return themes.filter((t) => {
      const matchCat = category === "all" || t.category === category;
      const matchQ =
        !q ||
        t.name.toLowerCase().includes(q) ||
        t.description.toLowerCase().includes(q) ||
        t.category.toLowerCase().includes(q);
      return matchCat && matchQ;
    });
  }, [themes, category, search]);

  return (
    <div className="min-h-screen flex flex-col bg-[#030705] text-foreground">
      {/* Navbar */}
      <header className="sticky top-0 z-40 border-b border-border/60 bg-card/50 backdrop-blur-md">
        <div className="mx-auto flex h-14 max-w-6xl items-center justify-between gap-4 px-5">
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
              Gallery
            </span>
          </div>

          <Link href="/studio">
            <Button size="sm" className="h-8 rounded-lg gap-1.5">
              Open Studio
              <ArrowUpRight className="h-3.5 w-3.5" />
            </Button>
          </Link>
        </div>
      </header>

      <main className="mx-auto w-full max-w-6xl flex-1 px-5 py-10 space-y-12">
        {/* Hero heading + filters */}
        <section className="space-y-6">
          <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
            <div>
              <div className="inline-flex items-center gap-1.5 rounded-full border border-primary/25 bg-primary/10 px-2.5 py-0.5 text-[11px] font-medium text-primary mb-2">
                <Palette className="h-3 w-3" />
                {themes.length || 17} Built-in Themes
              </div>
              <h1 className="text-3xl font-bold tracking-tight">Theme Gallery</h1>
              <p className="mt-1 text-sm text-muted-foreground">
                Explore every heatmap theme and jump straight into the Studio to customize it.
              </p>
            </div>

            <div className="relative w-full sm:w-64">
              <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-muted-foreground" />
              <input
                type="text"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search themes…"
                className="h-9 w-full rounded-lg border border-border/60 bg-secondary/40 pl-8 pr-3 text-xs placeholder:text-muted-foreground/70 focus:border-primary/60 focus:outline-none focus:ring-1 focus:ring-primary/40"
              />
            </div>
          </div>

          {/* Category pills */}
          <div className="flex flex-wrap gap-1.5">
            {categories.map((cat) => (
              <button
                key={cat}
                type="button"
                onClick={() => setCategory(cat)}
                className={cn(
                  "rounded-full border px-3 py-1 text-xs font-medium capitalize transition-colors",
                  category === cat
                    ? "border-primary/50 bg-primary/15 text-primary"
                    : "border-border/60 bg-secondary/30 text-muted-foreground hover:border-border hover:text-foreground"
                )}
              >
                {cat}
              </button>
            ))}
          </div>

          {/* Theme grid */}
          {loading ? (
            <div className="flex items-center justify-center py-20 text-sm text-muted-foreground">
              <Loader2 className="mr-2 h-5 w-5 animate-spin text-primary" />
              Loading gallery…
            </div>
          ) : filteredThemes.length === 0 ? (
            <div className="rounded-2xl border border-dashed border-border/60 py-14 text-center text-sm text-muted-foreground">
              No themes match your filter.
            </div>
          ) : (
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {filteredThemes.map((t) => {
                const palette = [
                  t.preview_colors.empty,
                  ...t.preview_colors.levels.slice(0, 4),
                ];
                return (
                  <div
                    key={t.id}
                    className="group flex flex-col overflow-hidden rounded-2xl border border-border/60 bg-card/40 hover:border-primary/40 transition-all"
                  >
                    {/* Miniature heatmap preview */}
                    <div
                      className="flex items-center justify-center px-5 py-6 border-b border-border/40"
                      style={{ backgroundColor: t.preview_colors.bg }}
                    >
                      <div className="grid grid-flow-col grid-rows-5 gap-1">
                        {Array.from({ length: 18 * 5 }).map((_, i) => (
                          <span
                            key={i}
                            className="h-2.5 w-2.5 rounded-[2.5px]"
                            style={{ backgroundColor: palette[miniLevel(i)] || palette[0] }}
                          />
                        ))}
                      </div>
                    </div>

                    {/* Metadata */}
                    <div className="flex flex-1 flex-col p-4">
                      <div className="flex items-center justify-between gap-2">
                        <h2 className="text-sm font-semibold text-foreground">
                          {t.name}
                        </h2>
                        <span className="rounded-full bg-secondary/60 px-2 py-0.5 text-[10px] capitalize text-muted-foreground">
                          {t.category}
                        </span>
                      </div>
                      <p className="mt-1 flex-1 text-xs leading-relaxed text-muted-foreground">
                        {t.description}
                      </p>

                      <div className="mt-4 flex items-center justify-between">
                        <div className="flex gap-1">
                          {t.preview_colors.levels.slice(0, 4).map((c, idx) => (
                            <span
                              key={idx}
                              className="h-3 w-3 rounded-[3px] border border-white/10"
                              style={{ backgroundColor: c }}
                            />
                          ))}
                        </div>
                        <Link
                          href={`/studio?theme=${encodeURIComponent(t.id)}`}
                          className="inline-flex items-center gap-1 rounded-lg border border-primary/30 bg-primary/10 px-2.5 py-1 text-xs font-medium text-primary hover:bg-primary/20 transition-colors"
                        >
                          Open in Studio
                          <ArrowUpRight className="h-3 w-3" />
                        </Link>
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </section>

        {/* Community Saved Designs */}
        {designs.length > 0 && (
          <section className="space-y-4 border-t border-border/50 pt-10">
            <div className="flex items-center gap-2">
              <Bookmark className="h-4 w-4 text-primary" />
              <h2 className="text-xl font-bold tracking-tight">
                Saved Designs
              </h2>
            </div>

            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              {designs.slice(0, 9).map((d) => (
                <div
                  key={d.public_id}
                  className="flex flex-col justify-between rounded-xl border border-border/60 bg-card/40 p-4 hover:border-border transition-colors"
                >
                  <div>
                    <div className="truncate text-sm font-semibold text-foreground">
                      {d.name}
                    </div>
                    <div className="mt-0.5 text-xs text-muted-foreground">
                      @{d.github_username} · {d.theme_id} · {d.visualization_type}
                    </div>
                  </div>
                  <div className="mt-3 flex items-center gap-2">
                    <Link
                      href={`/design/${encodeURIComponent(d.public_id)}`}
                      className="inline-flex items-center gap-1 rounded-md border border-border/60 bg-secondary/40 px-2.5 py-1 text-xs text-foreground hover:bg-accent transition-colors"
                    >
                      View
                      <ExternalLink className="h-3 w-3" />
                    </Link>
                    <Link
                      href={`/studio?user=${encodeURIComponent(d.github_username)}&theme=${encodeURIComponent(d.theme_id)}&type=${encodeURIComponent(d.visualization_type)}`}
                      className="inline-flex items-center gap-1 rounded-md bg-primary/15 px-2.5 py-1 text-xs font-medium text-primary hover:bg-primary/25 transition-colors"
                    >
                      Remix
                      <ArrowUpRight className="h-3 w-3" />
                    </Link>
                  </div>
                </div>
              ))}
            </div>
          </section>
        )}
      </main>
    </div>
  );
}
