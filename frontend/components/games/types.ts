export interface GameTheme {
  id: string;
  name: string;
  accent: string;
  bg: string;
  empty: string;
  levels: string[];
}

export interface GameProps {
  theme: GameTheme;
  onScore: (score: number) => void;
}
