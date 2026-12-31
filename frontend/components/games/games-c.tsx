"use client";

import { useCallback, useEffect, useState } from "react";
import { RotateCcw } from "lucide-react";
import { Button } from "@/components/ui/button";
import type { GameProps } from "./types";

// 13. Glassmorphism — Prism Pair Match (memory flip)
const SYMBOLS = ["◆", "◇", "▲", "●", "★", "✦", "◈", "⬢"];
export function GlassMemoryGame({ theme, onScore }: GameProps) {
  const build = () => {
    const d = [...SYMBOLS, ...SYMBOLS];
    for (let i = d.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [d[i], d[j]] = [d[j], d[i]];
    }
    return d;
  };
  const [deck, setDeck] = useState<string[]>(() => build());
  const [flipped, setFlipped] = useState<number[]>([]);
  const [matched, setMatched] = useState<number[]>([]);
  const [moves, setMoves] = useState(0);
  const won = matched.length === deck.length;

  useEffect(() => {
    if (won && moves > 0) onScore(Math.max(20, 220 - moves * 8));
  }, [won, moves, onScore]);

  const flip = (idx: number) => {
    if (flipped.length === 2 || flipped.includes(idx) || matched.includes(idx)) return;
    const next = [...flipped, idx];
    setFlipped(next);
    if (next.length === 2) {
      setMoves((m) => m + 1);
      if (deck[next[0]] === deck[next[1]]) {
        setMatched((m) => [...m, next[0], next[1]]);
        setFlipped([]);
      } else {
        setTimeout(() => setFlipped([]), 520);
      }
    }
  };

  return (
    <div className="flex flex-col items-center gap-3">
      <div className="flex w-full items-center justify-between text-xs font-mono">
        <span style={{ color: theme.accent }}>MOVES {moves}</span>
        {won && <span className="text-indigo-300">IRIDESCENT!</span>}
        <Button size="sm" variant="outline" className="h-7 px-2 text-xs" onClick={() => { setDeck(build()); setFlipped([]); setMatched([]); setMoves(0); }}>
          <RotateCcw className="h-3 w-3" /> Shuffle
        </Button>
      </div>
      <div className="grid grid-cols-4 gap-2 rounded-xl border border-white/15 p-3 backdrop-blur" style={{ backgroundColor: theme.bg }}>
        {deck.map((s, i) => {
          const open = flipped.includes(i) || matched.includes(i);
          return (
            <button
              key={i}
              type="button"
              onClick={() => flip(i)}
              className="flex h-12 w-12 items-center justify-center rounded-lg border border-white/15 text-lg font-bold transition-all"
              style={{
                backgroundColor: open ? "rgba(129,140,248,0.4)" : "rgba(255,255,255,0.06)",
                color: open ? "#f1f5f9" : "transparent",
              }}
            >
              {open ? s : "?"}
            </button>
          );
        })}
      </div>
      <p className="text-[11px] text-muted-foreground">Match all 8 frosted prism pairs</p>
    </div>
  );
}

// 14. Material — 2048 Elevation Merge
export function Material2048Game({ theme, onScore }: GameProps) {
  const spawn = (b: number[]): number[] => {
    const empty = b.map((v, i) => (v === 0 ? i : -1)).filter((i) => i >= 0);
    if (!empty.length) return b;
    const next = [...b];
    next[empty[Math.floor(Math.random() * empty.length)]] = Math.random() < 0.85 ? 2 : 4;
    return next;
  };
  const init = () => spawn(spawn(Array(16).fill(0)));
  const [board, setBoard] = useState<number[]>(() => init());
  const [score, setScore] = useState(0);

  useEffect(() => {
    if (score > 0) onScore(score);
  }, [score, onScore]);

  const slideLine = (line: number[]): { out: number[]; gained: number } => {
    const arr = line.filter((x) => x > 0);
    let gained = 0;
    for (let i = 0; i < arr.length - 1; i++) {
      if (arr[i] === arr[i + 1]) {
        arr[i] *= 2;
        gained += arr[i];
        arr.splice(i + 1, 1);
      }
    }
    while (arr.length < 4) arr.push(0);
    return { out: arr, gained };
  };

  const move = useCallback((dir: "left" | "right" | "up" | "down") => {
    setBoard((prev) => {
      const next = [...prev];
      let gained = 0;
      for (let i = 0; i < 4; i++) {
        const idxs =
          dir === "left" ? [i * 4, i * 4 + 1, i * 4 + 2, i * 4 + 3] :
          dir === "right" ? [i * 4 + 3, i * 4 + 2, i * 4 + 1, i * 4] :
          dir === "up" ? [i, i + 4, i + 8, i + 12] :
          [i + 12, i + 8, i + 4, i];
        const res = slideLine(idxs.map((k) => prev[k]));
        gained += res.gained;
        idxs.forEach((k, p) => (next[k] = res.out[p]));
      }
      if (next.every((v, idx) => v === prev[idx])) return prev;
      if (gained > 0) setScore((s) => s + gained);
      return spawn(next);
    });
  }, []);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const k = e.key.toLowerCase();
      if (k === "arrowleft" || k === "a") move("left");
      else if (k === "arrowright" || k === "d") move("right");
      else if (k === "arrowup" || k === "w") move("up");
      else if (k === "arrowdown" || k === "s") move("down");
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [move]);

  return (
    <div className="flex flex-col items-center gap-3">
      <div className="flex w-64 items-center justify-between text-xs font-mono">
        <span style={{ color: theme.accent }}>SCORE {score}</span>
        <Button size="sm" variant="outline" className="h-7 px-2 text-xs" onClick={() => { setBoard(init()); setScore(0); }}>
          <RotateCcw className="h-3 w-3" /> Reset
        </Button>
      </div>
      <div className="grid grid-cols-4 gap-1.5 rounded-xl border border-white/10 p-2.5" style={{ backgroundColor: theme.bg }}>
        {board.map((v, i) => (
          <div
            key={i}
            className="flex h-14 w-14 items-center justify-center rounded-lg font-mono text-sm font-bold shadow-md transition-all"
            style={{
              backgroundColor: v === 0 ? theme.empty : v >= 16 ? theme.accent : theme.levels[Math.min(3, Math.floor(Math.log2(v)) - 1)] || theme.accent,
              color: v >= 16 ? "#0d1117" : "#e0e0e0",
            }}
          >
            {v > 0 ? v : ""}
          </div>
        ))}
      </div>
      <p className="text-[11px] text-muted-foreground">Use Arrows / WASD to slide & merge elevated tiles</p>
    </div>
  );
}

// 15. High Contrast — Shape Matcher (hit matching geometric shape fast)
const HC_SHAPES = ["●", "/", "+", "■"];
export function HighContrastShapeGame({ theme, onScore }: GameProps) {
  const [target, setTarget] = useState(0);
  const [score, setScore] = useState(0);
  const [timeLeft, setTimeLeft] = useState(20);

  useEffect(() => {
    if (score > 0) onScore(score);
  }, [score, onScore]);

  useEffect(() => {
    if (timeLeft <= 0) return;
    const t = setInterval(() => setTimeLeft((v) => Math.max(0, v - 1)), 1000);
    return () => clearInterval(t);
  }, [timeLeft]);

  const hit = (i: number) => {
    if (timeLeft <= 0) return;
    if (i === target) {
      setScore((s) => s + 15);
      setTarget((p) => (p + 1 + Math.floor(Math.random() * 3)) % 4);
    } else {
      setTimeLeft((v) => Math.max(0, v - 1));
    }
  };

  return (
    <div className="flex w-full max-w-sm flex-col items-center gap-3">
      <div className="flex w-full items-center justify-between text-xs font-mono font-bold">
        <span style={{ color: "#00ff00" }}>SCORE {String(score).padStart(4, "0")}</span>
        <span className="text-white">{timeLeft}s</span>
        <Button size="sm" variant="outline" className="h-7 px-2 text-xs" onClick={() => { setScore(0); setTimeLeft(20); }}>
          <RotateCcw className="h-3 w-3" /> Reset
        </Button>
      </div>
      <div className="flex h-20 w-full items-center justify-center rounded-lg border-2 border-white bg-black text-4xl font-bold text-[#00ff00]">
        {HC_SHAPES[target]}
      </div>
      <div className="grid w-full grid-cols-4 gap-2">
        {HC_SHAPES.map((s, i) => (
          <button
            key={i}
            type="button"
            onClick={() => hit(i)}
            className="h-14 rounded-lg border-2 border-white bg-black text-2xl font-bold text-white hover:bg-white hover:text-black transition-colors"
          >
            {s}
          </button>
        ))}
      </div>
      <p className="text-[11px] text-muted-foreground">Match the target shape shown above</p>
    </div>
  );
}

// 16. Winter — Snowball / Snowflake Catcher
export function WinterCatcherGame({ theme, onScore }: GameProps) {
  const W = 7;
  const H = 8;
  const [sled, setSled] = useState(3);
  const [flakes, setFlakes] = useState<[number, number][]>([[2, 0]]);
  const [score, setScore] = useState(0);

  useEffect(() => {
    if (score > 0) onScore(score);
  }, [score, onScore]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const k = e.key.toLowerCase();
      if (k === "arrowleft" || k === "a") setSled((x) => Math.max(0, x - 1));
      else if (k === "arrowright" || k === "d") setSled((x) => Math.min(W - 1, x + 1));
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  useEffect(() => {
    const t = setInterval(() => {
      setFlakes((prev) => {
        const next: [number, number][] = [];
        let caught = 0;
        for (const [fx, fy] of prev) {
          const ny = fy + 1;
          if (ny === H - 1 && fx === sled) caught++;
          else if (ny < H) next.push([fx, ny]);
        }
        if (caught > 0) setScore((s) => s + caught * 10);
        if (Math.random() < 0.65) next.push([Math.floor(Math.random() * W), 0]);
        return next;
      });
    }, 280);
    return () => clearInterval(t);
  }, [sled]);

  const flakeSet = new Set(flakes.map(([x, y]) => `${x},${y}`));
  return (
    <div className="flex flex-col items-center gap-3">
      <div className="flex w-full items-center justify-between text-xs font-mono">
        <span style={{ color: "#7dd3fc" }}>FLAKES {score}</span>
        <Button size="sm" variant="outline" className="h-7 px-2 text-xs" onClick={() => { setScore(0); setFlakes([[2, 0]]); }}>
          <RotateCcw className="h-3 w-3" /> Reset
        </Button>
      </div>
      <div className="grid gap-1 rounded-xl border border-sky-300/30 p-2.5" style={{ backgroundColor: theme.bg, gridTemplateColumns: `repeat(${W}, minmax(0, 1fr))` }}>
        {Array.from({ length: W * H }).map((_, i) => {
          const x = i % W;
          const y = Math.floor(i / W);
          const isSled = y === H - 1 && x === sled;
          const isFlake = flakeSet.has(`${x},${y}`);
          return (
            <button
              key={i}
              type="button"
              onClick={() => setSled(x)}
              className="flex h-7 w-7 items-center justify-center rounded text-xs"
              style={{
                backgroundColor: isSled ? "#7dd3fc" : theme.empty,
                color: isFlake ? "#f0f9ff" : "#0b1420",
              }}
            >
              {isFlake ? "❄" : ""}
            </button>
          );
        })}
      </div>
      <p className="text-[11px] text-muted-foreground">Arrows / A-D (or tap column) to catch falling snowflakes</p>
    </div>
  );
}

// 17. Custom Gradient — Palette Eye Test (pick the slightly different shade!)
export function CustomColorOddGame({ theme, onScore }: GameProps) {
  const [score, setScore] = useState(0);
  const [odd, setOdd] = useState(5);
  const baseHex = theme.accent.startsWith("#") ? theme.accent : "#39d353";
  const level = Math.floor(score / 20) + 1;
  const diff = Math.max(0.12, 0.42 - level * 0.04);

  useEffect(() => {
    if (score > 0) onScore(score);
  }, [score, onScore]);

  const pick = (i: number) => {
    if (i === odd) {
      setScore((s) => s + 10);
      setOdd(Math.floor(Math.random() * 16));
    } else {
      setScore(0);
    }
  };

  return (
    <div className="flex flex-col items-center gap-3">
      <div className="flex w-64 items-center justify-between text-xs font-mono">
        <span style={{ color: baseHex }}>STREAK {score / 10}</span>
        <span>LVL {level}</span>
      </div>
      <div className="grid grid-cols-4 gap-2 rounded-xl border border-white/10 p-3" style={{ backgroundColor: theme.bg }}>
        {Array.from({ length: 16 }).map((_, i) => (
          <button
            key={i}
            type="button"
            onClick={() => pick(i)}
            className="h-12 w-12 rounded-lg transition-transform active:scale-95"
            style={{
              backgroundColor: baseHex,
              opacity: i === odd ? 1 - diff : 1,
            }}
          />
        ))}
      </div>
      <p className="text-[11px] text-muted-foreground">Spot the odd shade rendered in your custom primary color</p>
    </div>
  );
}
