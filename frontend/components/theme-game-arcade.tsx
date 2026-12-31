"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { Copy, Gamepad2, Trophy, X, Zap } from "lucide-react";
import { toast } from "sonner";
import type { ContributionData, ThemeMeta } from "@/lib/api";
import type { GameContributionStats, GameProps, GameTheme } from "./games/types";
import {
  ClassicPushGame,
  MinimalZenGame,
  MonochromeShutterGame,
  NeonSnakeGame,
  RetroDodgerGame,
  TerminalTyperGame,
} from "./games/games-a";
import {
  AuroraSimonGame,
  CyberBreachGame,
  ForestPestGame,
  OceanBubbleGame,
  PastelLightsOutGame,
  SunsetFlappyGame,
} from "./games/games-b";
import {
  CustomColorOddGame,
  GlassMemoryGame,
  HighContrastShapeGame,
  Material2048Game,
  WinterCatcherGame,
} from "./games/games-c";

const GAME_REGISTRY: Record<
  string,
  { title: string; subtitle: string; Component: React.ComponentType<GameProps> }
> = {
  classic: {
    title: "Commit Push Sprint",
    subtitle: "Push as many commits as you can before CI closes!",
    Component: ClassicPushGame,
  },
  minimal: {
    title: "Zen Timing Ring",
    subtitle: "Tap or press Space the instant the ring aligns.",
    Component: MinimalZenGame,
  },
  neon_glow: {
    title: "Circuit Snake",
    subtitle: "Guide the glowing neon trace across the PCB grid.",
    Component: NeonSnakeGame,
  },
  retro_pixel: {
    title: "Asteroid Dodger",
    subtitle: "Dodge incoming 8-bit asteroids with Arrows / A-D.",
    Component: RetroDodgerGame,
  },
  terminal_green: {
    title: "CLI Speedrun",
    subtitle: "Type dev commands cleanly to keep uptime green.",
    Component: TerminalTyperGame,
  },
  monochrome: {
    title: "Film Shutter Focus",
    subtitle: "Snap the shutter when the needle hits center focus.",
    Component: MonochromeShutterGame,
  },
  ocean_blue: {
    title: "Bubble Pop",
    subtitle: "Pop rising bubbles before your air runs out.",
    Component: OceanBubbleGame,
  },
  sunset_gradient: {
    title: "Flappy Sun",
    subtitle: "Float the golden sun through the dusk horizon gaps.",
    Component: SunsetFlappyGame,
  },
  cyberpunk: {
    title: "Netrunner Hex Breach",
    subtitle: "Locate the target hex code inside the ICE matrix.",
    Component: CyberBreachGame,
  },
  pastel: {
    title: "Cozy Lights Out",
    subtitle: "Flip + neighbors until the whole journal is calm.",
    Component: PastelLightsOutGame,
  },
  forest: {
    title: "Sprout Guardian",
    subtitle: "Bonk pests popping up across your woodland grove.",
    Component: ForestPestGame,
  },
  aurora: {
    title: "Aurora Simon",
    subtitle: "Memorize and repeat the glowing ribbon sequence.",
    Component: AuroraSimonGame,
  },
  glassmorphism: {
    title: "Prism Pair Match",
    subtitle: "Flip frosted glass cards to match all 8 gem pairs.",
    Component: GlassMemoryGame,
  },
  material: {
    title: "2048 Elevation Merge",
    subtitle: "Slide raised tiles with Arrows/WASD to merge powers of 2.",
    Component: Material2048Game,
  },
  high_contrast: {
    title: "Shape Matcher",
    subtitle: "Hit the matching geometric shape as fast as possible.",
    Component: HighContrastShapeGame,
  },
  winter: {
    title: "Snowflake Catcher",
    subtitle: "Slide your sled left/right to catch falling snowflakes.",
    Component: WinterCatcherGame,
  },
  custom_gradient: {
    title: "Palette Eye Test",
    subtitle: "Spot the odd shade rendered in your custom primary color.",
    Component: CustomColorOddGame,
  },
};

const HS_KEY = "gitch:game_highscores";

function readHighScore(themeId: string): number {
  if (typeof window === "undefined") return 0;
  try {
    const map = JSON.parse(window.localStorage.getItem(HS_KEY) || "{}");
    return Number(map[themeId] || 0);
  } catch {
    return 0;
  }
}

function writeHighScore(themeId: string, score: number) {
  if (typeof window === "undefined") return;
  try {
    const map = JSON.parse(window.localStorage.getItem(HS_KEY) || "{}");
    if (score > Number(map[themeId] || 0)) {
      map[themeId] = score;
      window.localStorage.setItem(HS_KEY, JSON.stringify(map));
    }
  } catch {
    // ignore storage errors
  }
}

interface ThemeGameArcadeProps {
  open: boolean;
  onClose: () => void;
  theme?: ThemeMeta;
  customPrimary?: string;
  contributions?: ContributionData | null;
}

export function ThemeGameArcade({
  open,
  onClose,
  theme,
  customPrimary,
  contributions,
}: ThemeGameArcadeProps) {
  const themeId = theme?.id || "classic";
  const entry = GAME_REGISTRY[themeId] || GAME_REGISTRY.classic;
  const gameTheme: GameTheme = useMemo(
    () => ({
      id: themeId,
      name: theme?.name || "Classic GitHub",
      accent: customPrimary || theme?.preview_colors.accent || "#39d353",
      bg: theme?.preview_colors.bg || "#0d1117",
      empty: theme?.preview_colors.empty || "#161b22",
      levels: theme?.preview_colors.levels || ["#0e4429", "#006d32", "#26a641", "#39d353"],
    }),
    [themeId, theme, customPrimary]
  );

  const [highScore, setHighScore] = useState(0);

  const contributionStats: GameContributionStats | undefined = useMemo(() => {
    if (!contributions?.days?.length) return undefined;
    const peakCount = Math.max(
      0,
      ...contributions.days.map((d) => d.count || 0)
    );
    const activeDays = contributions.days.filter((d) => (d.count || 0) > 0).length;
    return {
      username: contributions.username,
      total: contributions.total_contributions,
      peakCount,
      activeDays,
      days: contributions.days,
    };
  }, [contributions]);

  // Real-data bonus multiplier (up to 1.5x when user has strong activity!)
  const bonusMult = useMemo(() => {
    if (!contributionStats) return 1;
    if (contributionStats.peakCount >= 40) return 1.5;
    if (contributionStats.peakCount >= 20) return 1.25;
    if (contributionStats.activeDays >= 100) return 1.15;
    return 1;
  }, [contributionStats]);

  useEffect(() => {
    if (open) setHighScore(readHighScore(themeId));
  }, [open, themeId]);

  const handleScore = useCallback(
    (rawScore: number) => {
      const score = Math.round(rawScore * bonusMult);
      writeHighScore(themeId, score);
      setHighScore((prev) => Math.max(prev, score));
    },
    [themeId, bonusMult]
  );

  function copyScoreBadge() {
    const apiBase =
      process.env.NEXT_PUBLIC_API_URL || "http://localhost:5000";
    const user = contributions?.username || "gitch";
    const url = `${apiBase}/heatmap/${encodeURIComponent(user)}/badge.svg?kind=score&score=${highScore}&theme=${encodeURIComponent(themeId)}`;
    navigator.clipboard.writeText(`![${entry.title} High Score](${url})`);
    toast.success("High-score badge Markdown copied!");
  }

  if (!open) return null;

  const ActiveGame = entry.Component;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <div
        className="fixed inset-0 bg-black/70 backdrop-blur-sm"
        onClick={onClose}
      />
      <div className="relative z-10 w-full max-w-md rounded-2xl border border-border/70 bg-card p-5 shadow-2xl">
        <div className="mb-4 flex items-start justify-between gap-3">
          <div className="flex items-center gap-2.5">
            <div
              className="flex h-9 w-9 items-center justify-center rounded-xl border border-white/10"
              style={{ backgroundColor: `${gameTheme.accent}22`, color: gameTheme.accent }}
            >
              <Gamepad2 className="h-5 w-5" />
            </div>
            <div>
              <h2 className="text-sm font-bold text-foreground">{entry.title}</h2>
              <p className="text-[11px] text-muted-foreground">{gameTheme.name} Theme</p>
            </div>
          </div>

          <div className="flex items-center gap-1.5">
            <button
              type="button"
              onClick={copyScoreBadge}
              title="Copy shareable high-score badge Markdown"
              className="inline-flex items-center gap-1 rounded-full border border-amber-500/30 bg-amber-500/10 px-2.5 py-0.5 font-mono text-[10px] font-semibold text-amber-300 hover:bg-amber-500/20 transition-colors"
            >
              <Trophy className="h-3 w-3" />
              BEST {highScore}
              <Copy className="h-2.5 w-2.5 opacity-70" />
            </button>
            <button
              type="button"
              onClick={onClose}
              className="flex h-7 w-7 items-center justify-center rounded-lg text-muted-foreground hover:bg-accent hover:text-foreground transition-colors"
              aria-label="Close arcade"
            >
              <X className="h-4 w-4" />
            </button>
          </div>
        </div>

        <p className="mb-3 text-xs text-muted-foreground">{entry.subtitle}</p>

        {contributionStats && (
          <div className="mb-4 flex items-center justify-between rounded-lg border border-primary/25 bg-primary/10 px-3 py-1.5 text-[11px]">
            <span className="inline-flex items-center gap-1.5 font-medium text-primary">
              <Zap className="h-3 w-3" />
              Synced with @{contributionStats.username} · peak {contributionStats.peakCount}
            </span>
            {bonusMult > 1 && (
              <span className="rounded bg-primary/20 px-1.5 py-0.5 font-mono text-[10px] font-bold text-primary">
                {bonusMult}× BONUS
              </span>
            )}
          </div>
        )}

        <div className="flex justify-center">
          <ActiveGame
            key={themeId}
            theme={gameTheme}
            onScore={handleScore}
            contributionStats={contributionStats}
          />
        </div>
      </div>
    </div>
  );
}
