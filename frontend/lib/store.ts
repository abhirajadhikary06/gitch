"use client";

import { create } from "zustand";
import type { ContributionData, DesignConfig } from "./api";

export type StudioState = {
  username: string;
  setUsername: (u: string) => void;
  contributions: ContributionData | null;
  setContributions: (c: ContributionData | null) => void;
  loading: boolean;
  setLoading: (v: boolean) => void;
  error: string | null;
  setError: (e: string | null) => void;
  svg: string | null;
  setSvg: (s: string | null) => void;
  config: DesignConfig;
  updateConfig: (partial: Partial<DesignConfig>) => void;
  previewBg: "dark" | "light" | "transparent";
  setPreviewBg: (bg: "dark" | "light" | "transparent") => void;
  zoom: number;
  setZoom: (z: number) => void;
};

const defaultConfig: DesignConfig = {
  theme_id: "classic",
  visualization_type: "calendar",
  cell_size: 12,
  cell_gap: 3,
  cell_radius: 2,
  show_month_labels: true,
  show_weekday_labels: true,
  show_legend: true,
  show_total: true,
  show_year: false,
  show_hud: true,
  show_header: false,
  animate: false,
  orientation: "horizontal",
};

export const useStudioStore = create<StudioState>((set) => ({
  username: "",
  setUsername: (username) => set({ username }),
  contributions: null,
  setContributions: (contributions) => set({ contributions }),
  loading: false,
  setLoading: (loading) => set({ loading }),
  error: null,
  setError: (error) => set({ error }),
  svg: null,
  setSvg: (svg) => set({ svg }),
  config: defaultConfig,
  updateConfig: (partial) =>
    set((s) => ({ config: { ...s.config, ...partial } })),
  previewBg: "dark",
  setPreviewBg: (previewBg) => set({ previewBg }),
  zoom: 1,
  setZoom: (zoom) => set({ zoom }),
}));
