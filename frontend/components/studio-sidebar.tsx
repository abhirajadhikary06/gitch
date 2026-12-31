"use client";

import { useEffect, useMemo, useState } from "react";
import {
  BarChart3,
  Calendar,
  Check,
  ChevronDown,
  CircleDot,
  Copy,
  Eye,
  GitCompare,
  Grid2x2,
  LayoutGrid,
  Palette,
  PanelLeftClose,
  PanelLeftOpen,
  RotateCcw,
  Save,
  Search,
  SlidersHorizontal,
  Sparkles,
  Trash2,
  TrendingUp,
  X,
} from "lucide-react";
import { toast } from "sonner";
import { Slider } from "@/components/ui/slider";
import { Switch } from "@/components/ui/switch";
import type { DesignConfig, ThemeMeta } from "@/lib/api";
import { cn } from "@/lib/utils";

const VIZ_ITEMS = [
  { id: "calendar", label: "Calendar", icon: Calendar },
  { id: "compact", label: "Compact", icon: LayoutGrid },
  { id: "pixel", label: "Pixel", icon: Grid2x2 },
  { id: "bars", label: "Bars", icon: BarChart3 },
  { id: "circular", label: "Circular", icon: CircleDot },
  { id: "timeline", label: "Timeline", icon: TrendingUp },
  { id: "compare", label: "Compare", icon: GitCompare },
] as const;

const DISPLAY_TOGGLES = [
  { key: "show_month_labels", label: "Month labels" },
  { key: "show_weekday_labels", label: "Weekday labels" },
  { key: "show_legend", label: "Color legend" },
  { key: "show_total", label: "Total count" },
  { key: "show_year", label: "Year label" },
  { key: "show_hud", label: "Stats HUD" },
  { key: "show_header", label: "Card header" },
  { key: "animate", label: "Animate SVG" },
] as const;

const DEFAULT_GRID = { cell_size: 12, cell_gap: 3, cell_radius: 2 };
const PRESETS_KEY = "gitch:custom_presets";

interface CustomPreset {
  id: string;
  name: string;
  theme_id: string;
  primary?: string;
  secondary?: string;
  bg?: string;
  show_glow?: boolean;
  glow_color?: string;
  glow_blur?: number;
}

function readPresets(): CustomPreset[] {
  if (typeof window === "undefined") return [];
  try {
    return JSON.parse(window.localStorage.getItem(PRESETS_KEY) || "[]");
  } catch {
    return [];
  }
}

function writePresets(presets: CustomPreset[]) {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.setItem(PRESETS_KEY, JSON.stringify(presets));
  } catch {
    // ignore storage errors
  }
}

type SectionKey = "theme" | "colors" | "viz" | "grid" | "display";

interface StudioSidebarProps {
  themes: ThemeMeta[];
  config: DesignConfig;
  updateConfig: (partial: Partial<DesignConfig>) => void;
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

export function StudioSidebar({
  themes,
  config,
  updateConfig,
  mobileOpen = false,
  onMobileClose,
}: StudioSidebarProps) {
  const [collapsed, setCollapsed] = useState(false);
  const [search, setSearch] = useState("");
  const [presets, setPresets] = useState<CustomPreset[]>([]);
  const [presetName, setPresetName] = useState("");

  useEffect(() => {
    setPresets(readPresets());
  }, []);

  function savePreset() {
    const name = presetName.trim() || `${config.theme_id} remix`;
    const next: CustomPreset = {
      id: `${Date.now()}`,
      name,
      theme_id: config.theme_id,
      primary: config.primary,
      secondary: config.secondary,
      bg: config.bg,
      show_glow: config.show_glow,
      glow_color: config.glow_color,
      glow_blur: config.glow_blur,
    };
    const updated = [next, ...presets].slice(0, 20);
    setPresets(updated);
    writePresets(updated);
    setPresetName("");
    toast.success(`Saved preset "${name}"`);
  }

  function applyPreset(p: CustomPreset) {
    updateConfig({
      theme_id: p.theme_id,
      primary: p.primary,
      secondary: p.secondary,
      bg: p.bg,
      show_glow: p.show_glow,
      glow_color: p.glow_color,
      glow_blur: p.glow_blur,
    });
    toast.success(`Applied "${p.name}"`);
  }

  function copyPresetLink(p: CustomPreset) {
    const q = new URLSearchParams({ theme: p.theme_id });
    if (p.primary) q.set("primary", p.primary);
    if (p.secondary) q.set("secondary", p.secondary);
    if (p.bg) q.set("bg", p.bg);
    if (p.show_glow !== undefined) q.set("show_glow", p.show_glow ? "1" : "0");
    if (p.glow_color) q.set("glow_color", p.glow_color);
    if (p.glow_blur !== undefined) q.set("glow_blur", String(p.glow_blur));
    const origin = typeof window !== "undefined" ? window.location.origin : "";
    navigator.clipboard.writeText(`${origin}/studio?${q.toString()}`);
    toast.success(`Share link copied for "${p.name}"`);
  }

  function deletePreset(id: string) {
    const updated = presets.filter((p) => p.id !== id);
    setPresets(updated);
    writePresets(updated);
    toast.success("Preset deleted");
  }
  const [openSections, setOpenSections] = useState<Record<SectionKey, boolean>>({
    theme: true,
    colors: false,
    viz: true,
    grid: true,
    display: true,
  });

  const activeTheme = useMemo(
    () => themes.find((t) => t.id === config.theme_id),
    [themes, config.theme_id]
  );

  const colorsDirty = Boolean(
    config.primary ||
      config.secondary ||
      config.bg ||
      config.show_glow !== undefined ||
      config.glow_color ||
      config.glow_blur !== undefined
  );

  function resetColors() {
    updateConfig({
      primary: undefined,
      secondary: undefined,
      bg: undefined,
      show_glow: undefined,
      glow_color: undefined,
      glow_blur: undefined,
    });
  }

  const filteredThemes = useMemo(() => {
    const q = search.trim().toLowerCase();
    if (!q) return themes;
    return themes.filter(
      (t) =>
        t.name.toLowerCase().includes(q) ||
        t.category.toLowerCase().includes(q)
    );
  }, [themes, search]);

  const gridDirty =
    config.cell_size !== DEFAULT_GRID.cell_size ||
    config.cell_gap !== DEFAULT_GRID.cell_gap ||
    config.cell_radius !== DEFAULT_GRID.cell_radius;

  function toggleSection(key: SectionKey) {
    setOpenSections((prev) => ({ ...prev, [key]: !prev[key] }));
  }

  function jumpToSection(key: SectionKey) {
    setCollapsed(false);
    setOpenSections((prev) => ({ ...prev, [key]: true }));
  }

  if (collapsed && !mobileOpen) {
    return (
      <aside className="hidden md:flex w-12 shrink-0 flex-col items-center gap-2 border-r border-border/60 bg-card/40 py-3 transition-all duration-200">
        <button
          type="button"
          onClick={() => setCollapsed(false)}
          title="Expand sidebar"
          className="flex h-8 w-8 items-center justify-center rounded-lg text-muted-foreground hover:bg-accent hover:text-foreground transition-colors"
        >
          <PanelLeftOpen className="h-4 w-4" />
        </button>
        <div className="my-1 h-px w-6 bg-border/60" />
        {(
          [
            ["theme", Palette, "Themes"],
            ["colors", Sparkles, "Colors & Glow"],
            ["viz", LayoutGrid, "Visualization"],
            ["grid", SlidersHorizontal, "Grid"],
            ["display", Eye, "Display"],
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
      </aside>
    );
  }

  const sidebarBody = (
    <>
      {/* Sidebar header */}
      <div className="flex items-center justify-between border-b border-border/50 px-4 py-2.5">
        <span className="text-sm font-semibold tracking-tight">Customize</span>
        {mobileOpen && onMobileClose ? (
          <button
            type="button"
            onClick={onMobileClose}
            title="Close customize panel"
            className="md:hidden flex h-7 w-7 items-center justify-center rounded-lg text-muted-foreground hover:bg-accent hover:text-foreground transition-colors"
          >
            <X className="h-4 w-4" />
          </button>
        ) : (
          <button
            type="button"
            onClick={() => setCollapsed(true)}
            title="Collapse sidebar"
            className="flex h-7 w-7 items-center justify-center rounded-lg text-muted-foreground hover:bg-accent hover:text-foreground transition-colors"
          >
            <PanelLeftClose className="h-4 w-4" />
          </button>
        )}
      </div>

      {/* Scrollable controls */}
      <div className="flex-1 overflow-y-auto p-3 space-y-3">
        {/* Theme selector */}
        <PanelSection
          title="Theme"
          icon={Palette}
          open={openSections.theme}
          onToggle={() => toggleSection("theme")}
        >
          <div className="relative mb-2.5">
            <Search className="pointer-events-none absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-muted-foreground" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search themes…"
              className="h-8 w-full rounded-lg border border-border/60 bg-secondary/50 pl-8 pr-2.5 text-xs placeholder:text-muted-foreground/70 focus:border-primary/60 focus:outline-none focus:ring-1 focus:ring-primary/40"
            />
          </div>

          <div className="space-y-1.5 max-h-60 overflow-y-auto pr-1">
            {filteredThemes.length === 0 ? (
              <p className="py-4 text-center text-xs text-muted-foreground">
                No matching themes
              </p>
            ) : (
              filteredThemes.map((t) => {
                const active = config.theme_id === t.id;
                return (
                  <button
                    key={t.id}
                    type="button"
                    onClick={() => updateConfig({ theme_id: t.id })}
                    className={cn(
                      "group w-full flex items-center gap-2.5 rounded-lg border px-2.5 py-2 text-left transition-all",
                      active
                        ? "border-primary/50 bg-primary/10 text-foreground shadow-sm"
                        : "border-transparent bg-secondary/25 text-muted-foreground hover:border-border/60 hover:bg-accent/60 hover:text-foreground"
                    )}
                  >
                    <div
                      className="flex shrink-0 items-center gap-0.5 rounded-md p-1 border border-white/10"
                      style={{ backgroundColor: t.preview_colors.bg }}
                    >
                      {t.preview_colors.levels.slice(0, 4).map((c, i) => (
                        <span
                          key={i}
                          className="h-2.5 w-2.5 rounded-[3px]"
                          style={{ backgroundColor: c }}
                        />
                      ))}
                    </div>
                    <div className="min-w-0 flex-1">
                      <div className="truncate text-xs font-medium leading-tight">
                        {t.name}
                      </div>
                      <div className="truncate text-[10px] capitalize text-muted-foreground/80">
                        {t.category}
                      </div>
                    </div>
                    {active && (
                      <Check className="h-3.5 w-3.5 shrink-0 text-primary" />
                    )}
                  </button>
                );
              })
            )}
          </div>
        </PanelSection>

        {/* Visualization type */}
        <PanelSection
          title="Visualization"
          icon={LayoutGrid}
          open={openSections.viz}
          onToggle={() => toggleSection("viz")}
        >
          <div className="grid grid-cols-2 gap-1.5">
            {VIZ_ITEMS.map(({ id, label, icon: Icon }) => {
              const active = config.visualization_type === id;
              return (
                <button
                  key={id}
                  type="button"
                  onClick={() => updateConfig({ visualization_type: id })}
                  className={cn(
                    "flex items-center gap-2 rounded-lg border px-2.5 py-2 text-xs font-medium transition-all",
                    active
                      ? "border-primary/50 bg-primary/15 text-primary shadow-sm"
                      : "border-border/40 bg-secondary/35 text-muted-foreground hover:border-border hover:bg-accent/60 hover:text-foreground"
                  )}
                >
                  <Icon className="h-3.5 w-3.5 shrink-0" />
                  <span className="truncate">{label}</span>
                </button>
              );
            })}
          </div>
        </PanelSection>

        {/* Custom colors & glow overrides */}
        <PanelSection
          title="Colors & Glow"
          icon={Sparkles}
          open={openSections.colors}
          onToggle={() => toggleSection("colors")}
          action={
            colorsDirty ? (
              <button
                type="button"
                onClick={resetColors}
                title="Reset color & glow overrides"
                className="flex items-center gap-1 rounded-md px-1.5 py-0.5 text-[10px] font-medium text-muted-foreground hover:bg-accent hover:text-foreground transition-colors"
              >
                <RotateCcw className="h-2.5 w-2.5" />
                Reset
              </button>
            ) : null
          }
        >
          <div className="space-y-3">
            {(
              [
                ["primary", "Primary", activeTheme?.preview_colors.accent || "#39d353"],
                ["secondary", "Secondary", activeTheme?.preview_colors.empty || "#161b22"],
                ["bg", "Background", activeTheme?.preview_colors.bg || "#0d1117"],
              ] as const
            ).map(([key, label, fallback]) => {
              const value = (config[key] as string | undefined) || fallback;
              return (
                <div key={key} className="flex items-center justify-between gap-2">
                  <span className="text-xs text-muted-foreground">{label}</span>
                  <label className="flex cursor-pointer items-center gap-2 rounded-lg border border-border/60 bg-secondary/40 px-2 py-1 hover:border-border transition-colors">
                    <input
                      type="color"
                      value={value.startsWith("#") ? value : fallback}
                      onChange={(e) => updateConfig({ [key]: e.target.value })}
                      className="h-4 w-4 cursor-pointer rounded border-0 bg-transparent p-0"
                    />
                    <span className="font-mono text-[10px] uppercase text-foreground">
                      {value.startsWith("#") ? value : "custom"}
                    </span>
                  </label>
                </div>
              );
            })}

            <div className="my-1 h-px bg-border/50" />

            <div className="flex items-center justify-between rounded-lg px-1 py-0.5">
              <label
                htmlFor="toggle-show-glow"
                className="cursor-pointer text-xs text-muted-foreground select-none"
              >
                Glow effect
              </label>
              <Switch
                id="toggle-show-glow"
                checked={Boolean(config.show_glow)}
                onCheckedChange={(checked) => updateConfig({ show_glow: checked })}
              />
            </div>

            {config.show_glow && (
              <div className="space-y-2.5 pt-0.5">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs text-muted-foreground">Glow color</span>
                  <label className="flex cursor-pointer items-center gap-2 rounded-lg border border-border/60 bg-secondary/40 px-2 py-1 hover:border-border transition-colors">
                    <input
                      type="color"
                      value={
                        config.glow_color ||
                        config.primary ||
                        activeTheme?.preview_colors.accent ||
                        "#39d353"
                      }
                      onChange={(e) => updateConfig({ glow_color: e.target.value })}
                      className="h-4 w-4 cursor-pointer rounded border-0 bg-transparent p-0"
                    />
                    <span className="font-mono text-[10px] uppercase text-foreground">
                      {config.glow_color ||
                        config.primary ||
                        activeTheme?.preview_colors.accent ||
                        "#39d353"}
                    </span>
                  </label>
                </div>

                <div>
                  <div className="mb-1.5 flex items-center justify-between text-xs">
                    <span className="text-muted-foreground">Glow blur</span>
                    <span className="rounded-md bg-secondary/80 px-1.5 py-0.5 font-mono text-[10px] text-foreground">
                      {config.glow_blur ?? 3}px
                    </span>
                  </div>
                  <Slider
                    min={1}
                    max={10}
                    step={0.5}
                    value={[config.glow_blur ?? 3]}
                    onValueChange={([v]) => updateConfig({ glow_blur: v })}
                  />
                </div>
              </div>
            )}

            <div className="my-1 h-px bg-border/50" />

            {/* Save & share custom theme presets */}
            <div className="space-y-2">
              <div className="text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
                Saved Presets
              </div>
              <div className="flex gap-1.5">
                <input
                  type="text"
                  value={presetName}
                  onChange={(e) => setPresetName(e.target.value)}
                  onKeyDown={(e) => e.key === "Enter" && savePreset()}
                  placeholder="Preset name…"
                  className="h-7 flex-1 rounded-md border border-border/60 bg-secondary/40 px-2 text-[11px] placeholder:text-muted-foreground/70 focus:border-primary/60 focus:outline-none"
                />
                <button
                  type="button"
                  onClick={savePreset}
                  title="Save custom preset"
                  className="flex h-7 w-7 shrink-0 items-center justify-center rounded-md bg-primary/15 text-primary hover:bg-primary/25 transition-colors"
                >
                  <Save className="h-3.5 w-3.5" />
                </button>
              </div>
              {presets.length > 0 && (
                <div className="max-h-32 space-y-1 overflow-y-auto pr-0.5">
                  {presets.map((p) => (
                    <div
                      key={p.id}
                      className="flex items-center gap-1.5 rounded-md border border-border/50 bg-secondary/25 px-2 py-1"
                    >
                      <span
                        className="h-2.5 w-2.5 shrink-0 rounded-full border border-white/15"
                        style={{ backgroundColor: p.primary || "#39d353" }}
                      />
                      <button
                        type="button"
                        onClick={() => applyPreset(p)}
                        className="min-w-0 flex-1 truncate text-left text-[11px] font-medium text-foreground hover:text-primary"
                      >
                        {p.name}
                      </button>
                      <button
                        type="button"
                        onClick={() => copyPresetLink(p)}
                        title="Copy shareable preset link"
                        className="text-muted-foreground hover:text-primary"
                      >
                        <Copy className="h-3 w-3" />
                      </button>
                      <button
                        type="button"
                        onClick={() => deletePreset(p.id)}
                        title="Delete preset"
                        className="text-muted-foreground hover:text-red-400"
                      >
                        <Trash2 className="h-3 w-3" />
                      </button>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </PanelSection>

        {/* Grid sliders */}
        <PanelSection
          title="Grid"
          icon={SlidersHorizontal}
          open={openSections.grid}
          onToggle={() => toggleSection("grid")}
          action={
            gridDirty ? (
              <button
                type="button"
                onClick={() => updateConfig(DEFAULT_GRID)}
                title="Reset grid defaults"
                className="flex items-center gap-1 rounded-md px-1.5 py-0.5 text-[10px] font-medium text-muted-foreground hover:bg-accent hover:text-foreground transition-colors"
              >
                <RotateCcw className="h-2.5 w-2.5" />
                Reset
              </button>
            ) : null
          }
        >
          <div className="space-y-3.5">
            <div>
              <div className="mb-1.5 flex items-center justify-between text-xs">
                <span className="text-muted-foreground">Cell size</span>
                <span className="rounded-md bg-secondary/80 px-1.5 py-0.5 font-mono text-[10px] text-foreground">
                  {config.cell_size}px
                </span>
              </div>
              <Slider
                min={6}
                max={20}
                step={1}
                value={[config.cell_size]}
                onValueChange={([v]) => updateConfig({ cell_size: v })}
              />
            </div>

            <div>
              <div className="mb-1.5 flex items-center justify-between text-xs">
                <span className="text-muted-foreground">Gap</span>
                <span className="rounded-md bg-secondary/80 px-1.5 py-0.5 font-mono text-[10px] text-foreground">
                  {config.cell_gap}px
                </span>
              </div>
              <Slider
                min={0}
                max={8}
                step={1}
                value={[config.cell_gap]}
                onValueChange={([v]) => updateConfig({ cell_gap: v })}
              />
            </div>

            <div>
              <div className="mb-1.5 flex items-center justify-between text-xs">
                <span className="text-muted-foreground">Corner radius</span>
                <span className="rounded-md bg-secondary/80 px-1.5 py-0.5 font-mono text-[10px] text-foreground">
                  {config.cell_radius}px
                </span>
              </div>
              <Slider
                min={0}
                max={10}
                step={1}
                value={[config.cell_radius]}
                onValueChange={([v]) => updateConfig({ cell_radius: v })}
              />
            </div>
          </div>
        </PanelSection>

        {/* Display toggles */}
        <PanelSection
          title="Display"
          icon={Eye}
          open={openSections.display}
          onToggle={() => toggleSection("display")}
        >
          <div className="space-y-1">
            {DISPLAY_TOGGLES.map(({ key, label }) => (
              <div
                key={key}
                className="flex items-center justify-between rounded-lg px-2 py-1.5 hover:bg-secondary/40 transition-colors"
              >
                <label
                  htmlFor={`toggle-${key}`}
                  className="cursor-pointer text-xs text-muted-foreground select-none"
                >
                  {label}
                </label>
                <Switch
                  id={`toggle-${key}`}
                  checked={config[key]}
                  onCheckedChange={(checked) => updateConfig({ [key]: checked })}
                />
              </div>
            ))}
            {config.show_header && (
              <div className="px-2 pt-1.5">
                <input
                  type="text"
                  value={config.tagline || ""}
                  onChange={(e) => updateConfig({ tagline: e.target.value })}
                  placeholder="Optional tagline…"
                  maxLength={80}
                  className="h-8 w-full rounded-lg border border-border/60 bg-secondary/40 px-2.5 text-xs placeholder:text-muted-foreground/70 focus:border-primary/60 focus:outline-none focus:ring-1 focus:ring-primary/40"
                />
              </div>
            )}
          </div>
        </PanelSection>
      </div>
    </>
  );

  return (
    <>
      <aside className="hidden md:flex w-72 shrink-0 flex-col border-r border-border/60 bg-card/30 backdrop-blur-sm transition-all duration-200">
        {sidebarBody}
      </aside>
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex md:hidden">
          <div
            className="fixed inset-0 bg-black/60 backdrop-blur-xs"
            onClick={onMobileClose}
          />
          <aside className="relative z-10 flex h-full w-72 max-w-[85vw] flex-col border-r border-border/60 bg-card shadow-2xl">
            {sidebarBody}
          </aside>
        </div>
      )}
    </>
  );
}
