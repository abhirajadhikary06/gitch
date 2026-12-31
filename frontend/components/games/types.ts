export interface GameTheme {
  id: string;
  name: string;
  accent: string;
  bg: string;
  empty: string;
  levels: string[];
}

export interface GameContributionStats {
  username?: string;
  total: number;
  peakCount: number;
  activeDays: number;
  days?: { date: string; count: number; level?: number }[];
}

export interface GameProps {
  theme: GameTheme;
  onScore: (score: number) => void;
  contributionStats?: GameContributionStats;
}
