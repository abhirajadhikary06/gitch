"use client";

import { useEffect, useState } from "react";
import { RotateCcw } from "lucide-react";
import { Button } from "@/components/ui/button";
import type { GameProps } from "./types";

// 7. Ocean Blue — Bubble Pop (rising bubbles float up from the abyss)
export function OceanBubbleGame({ theme, onScore }: GameProps) {
  const [bubbles, setBubbles] = useState<{ id: number; x: number; y: number; r: number }[]>([]);
  const [score, setScore] = useState(0);
  const [missed, setMissed] = useState(0);
  const nextId = useState(() => ({ v: 1 }))[0];

  useEffect(() => {
    if (score > 0) onScore(score);
  }, [score, onScore]);

  useEffect(() => {
    if (missed >= 8) return;
    const spawner = setInterval(() => {
      setBubbles((prev) => [
        ...prev.slice(-10),
        { id: nextId.v++, x: 10 + Math.random() * 80, y: 95, r: 22 + Math.random() * 14 },
      ]);
    }, 650);
    const mover = setInterval(() => {
      setBubbles((prev) => {
        const next = prev.map((b) => ({ ...b, y: b.y - 2.6 }));
        const escaped = next.filter((b) => b.y < -5).length;
        if (escaped > 0) setMissed((m) => m + escaped);
        return next.filter((b) => b.y >= -5);
      });
    }, 60);
    return () => {
      clearInterval(spawner);
      clearInterval(mover);
    };
  }, [missed, nextId]);

  const pop = (id: number) => {
    setBubbles((prev) => prev.filter((b) => b.id !== id));
    setScore((s) => s + 10);
  };

  const reset = () => {
    setBubbles([]);
    setScore(0);
    setMissed(0);
  };

  return (
    <div className="flex w-full max-w-sm flex-col gap-3">
      <div className="flex items-center justify-between text-xs font-mono">
        <span style={{ color: theme.accent }}>POPPED {score}</span>
        <span className="text-muted-foreground">AIR {Math.max(0, 8 - missed)}/8</span>
        <Button size="sm" variant="outline" className="h-7 px-2 text-xs" onClick={reset}>
          <RotateCcw className="h-3 w-3" /> Reset
        </Button>
      </div>
      <div
        className="relative h-56 w-full overflow-hidden rounded-xl border border-cyan-400/20"
        style={{ background: "linear-gradient(to bottom, #0e4d64, #0a1628)" }}
      >
        {missed >= 8 ? (
          <div className="flex h-full items-center justify-center font-mono text-sm text-cyan-200">
            Out of air! Score: {score}
          </div>
        ) : (
          bubbles.map((b) => (
            <button
              key={b.id}
              type="button"
              onClick={() => pop(b.id)}
              className="absolute -translate-x-1/2 -translate-y-1/2 rounded-full border-2 border-cyan-200/80 bg-cyan-300/25 hover:scale-110 transition-transform"
              style={{ left: `${b.x}%`, top: `${b.y}%`, width: b.r, height: b.r }}
            />
          ))
        )}
      </div>
      <p className="text-[11px] text-center text-muted-foreground">Pop rising bubbles before they escape the surface</p>
    </div>
  );
}

// 8. Sunset Gradient — Flappy Sun (keep the golden sun above the dusk horizon)
export function SunsetFlappyGame({ theme, onScore }: GameProps) {
  const [sunY, setSunY] = useState(50);
  const [vel, setVel] = useState(0);
  const [gateX, setGateX] = useState(100);
  const [gapY, setGapY] = useState(45);
  const [score, setScore] = useState(0);
  const [alive, setAlive] = useState(true);

  useEffect(() => {
    if (score > 0) onScore(score);
  }, [score, onScore]);

  useEffect(() => {
    if (!alive) return;
    const t = setInterval(() => {
      setSunY((y) => {
        const nextY = y + vel;
        if (nextY < 4 || nextY > 94) setAlive(false);
        return Math.max(4, Math.min(94, nextY));
      });
      setVel((v) => Math.min(3.5, v + 0.38));
      setGateX((gx) => {
        const nx = gx - 2.6;
        if (nx < 26 && nx > 16) {
          if (Math.abs(sunY - gapY) > 19) setAlive(false);
        }
        if (nx < -10) {
          setScore((s) => s + 10);
          setGapY(25 + Math.random() * 50);
          return 104;
        }
        return nx;
      });
    }, 35);
    return () => clearInterval(t);
  }, [alive, vel, sunY, gapY]);

  const flap = () => {
    if (!alive) {
      setSunY(50);
      setVel(0);
      setGateX(100);
      setScore(0);
      setAlive(true);
      return;
    }
    setVel(-4.8);
  };

  return (
    <div className="flex w-full max-w-sm flex-col gap-3">
      <div className="flex items-center justify-between text-xs font-mono">
        <span style={{ color: "#f2cc8f" }}>HORIZON {score}</span>
        {!alive && <span className="text-red-400">SUN SET</span>}
      </div>
      <button
        type="button"
        onClick={flap}
        className="relative h-52 w-full overflow-hidden rounded-xl border border-orange-400/20"
        style={{ background: "linear-gradient(to bottom, #1a0a0a, #4a1c1c, #c44536)" }}
      >
        <div
          className="absolute h-7 w-7 -translate-x-1/2 -translate-y-1/2 rounded-full bg-amber-200 shadow-[0_0_16px_#f2cc8f]"
          style={{ left: "21%", top: `${sunY}%` }}
        />
        <div
          className="absolute w-7 bg-[#1a0a0a]/90 border-x border-orange-400/40"
          style={{ left: `${gateX}%`, top: 0, height: `${Math.max(0, gapY - 19)}%` }}
        />
        <div
          className="absolute w-7 bg-[#1a0a0a]/90 border-x border-orange-400/40"
          style={{ left: `${gateX}%`, top: `${gapY + 19}%`, bottom: 0 }}
        />
        {!alive && (
          <div className="absolute inset-0 flex items-center justify-center bg-black/45 font-mono text-xs text-amber-200">
            Click to rise again
          </div>
        )}
      </button>
      <p className="text-[11px] text-center text-muted-foreground">Tap repeatedly to float the sun through the gaps</p>
    </div>
  );
}

// 9. Cyberpunk — Netrunner Hex Breach (find target hex code in matrix)
const HEX_POOL = ["1C", "55", "BD", "E9", "7A", "FF", "0E", "C4", "3F", "9B", "D2", "81"];
export function CyberBreachGame({ theme, onScore }: GameProps) {
  const makeGrid = () => Array.from({ length: 25 }, () => HEX_POOL[Math.floor(Math.random() * HEX_POOL.length)]);
  const [grid, setGrid] = useState<string[]>(() => makeGrid());
  const [target, setTarget] = useState<string>(() => grid[12]);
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

  const pick = (code: string) => {
    if (timeLeft <= 0) return;
    if (code === target) {
      setScore((s) => s + 20);
      const next = makeGrid();
      setGrid(next);
      setTarget(next[Math.floor(Math.random() * next.length)]);
    } else {
      setTimeLeft((v) => Math.max(0, v - 2));
    }
  };

  const reset = () => {
    const next = makeGrid();
    setGrid(next);
    setTarget(next[Math.floor(Math.random() * next.length)]);
    setScore(0);
    setTimeLeft(20);
  };

  return (
    <div className="flex flex-col items-center gap-3">
      <div className="flex w-full items-center justify-between text-xs font-mono">
        <span style={{ color: "#00f0ff" }}>BREACH {target}</span>
        <span style={{ color: "#f0ff00" }}>XP {score} · {timeLeft}s</span>
        <Button size="sm" variant="outline" className="h-7 px-2 text-xs" onClick={reset}>
          <RotateCcw className="h-3 w-3" /> Reset
        </Button>
      </div>
      <div className="grid grid-cols-5 gap-1.5 rounded-xl border border-pink-500/40 p-3" style={{ backgroundColor: theme.bg }}>
        {grid.map((code, i) => (
          <button
            key={i}
            type="button"
            onClick={() => pick(code)}
            className="h-10 w-10 rounded font-mono text-xs font-bold border border-purple-500/30 hover:border-cyan-400 hover:text-cyan-300 transition-colors"
            style={{ backgroundColor: theme.empty, color: "#f0e6ff" }}
          >
            {code}
          </button>
        ))}
      </div>
      <p className="text-[11px] text-muted-foreground">Tap every cell matching {target} before trace ends</p>
    </div>
  );
}

// 10. Pastel — Cozy Lights Out
export function PastelLightsOutGame({ theme, onScore }: GameProps) {
  const SIZE = 5;
  const makeBoard = () => {
    const b = Array(SIZE * SIZE).fill(false);
    for (const idx of [6, 12, 13, 18]) {
      const x = idx % SIZE;
      const y = Math.floor(idx / SIZE);
      [[x, y], [x - 1, y], [x + 1, y], [x, y - 1], [x, y + 1]].forEach(([nx, ny]) => {
        if (nx >= 0 && nx < SIZE && ny >= 0 && ny < SIZE) b[ny * SIZE + nx] = !b[ny * SIZE + nx];
      });
    }
    return b;
  };
  const [board, setBoard] = useState<boolean[]>(() => makeBoard());
  const [moves, setMoves] = useState(0);
  const solved = board.every((v) => !v);

  useEffect(() => {
    if (solved && moves > 0) onScore(Math.max(10, 150 - moves * 10));
  }, [solved, moves, onScore]);

  const toggle = (idx: number) => {
    const x = idx % SIZE;
    const y = Math.floor(idx / SIZE);
    setBoard((prev) => {
      const next = [...prev];
      [[x, y], [x - 1, y], [x + 1, y], [x, y - 1], [x, y + 1]].forEach(([nx, ny]) => {
        if (nx >= 0 && nx < SIZE && ny >= 0 && ny < SIZE) next[ny * SIZE + nx] = !next[ny * SIZE + nx];
      });
      return next;
    });
    setMoves((m) => m + 1);
  };

  return (
    <div className="flex flex-col items-center gap-3">
      <div className="flex w-full items-center justify-between text-xs font-mono">
        <span style={{ color: theme.accent }}>MOVES {moves}</span>
        {solved && <span className="text-emerald-400">COZY!</span>}
        <Button size="sm" variant="outline" className="h-7 px-2 text-xs" onClick={() => { setBoard(makeBoard()); setMoves(0); }}>
          <RotateCcw className="h-3 w-3" /> Reset
        </Button>
      </div>
      <div className="grid grid-cols-5 gap-1.5 rounded-xl p-3" style={{ backgroundColor: theme.bg }}>
        {board.map((on, i) => (
          <button
            key={i}
            type="button"
            onClick={() => toggle(i)}
            className="h-10 w-10 rounded-lg border border-black/10 transition-colors"
            style={{ backgroundColor: on ? theme.accent : theme.empty }}
          />
        ))}
      </div>
      <p className="text-[11px] text-muted-foreground">Flip + neighbors until every square is calm cream</p>
    </div>
  );
}

// 11. Forest — Sprout Guardian (whack the pest tiles before they wilt the grove)
export function ForestPestGame({ theme, onScore }: GameProps) {
  const [pest, setPest] = useState(4);
  const [score, setScore] = useState(0);
  const [timeLeft, setTimeLeft] = useState(20);

  useEffect(() => {
    if (score > 0) onScore(score);
  }, [score, onScore]);

  useEffect(() => {
    if (timeLeft <= 0) return;
    const t = setInterval(() => setTimeLeft((v) => Math.max(0, v - 1)), 1000);
    const hop = setInterval(() => setPest(Math.floor(Math.random() * 9)), 750);
    return () => {
      clearInterval(t);
      clearInterval(hop);
    };
  }, [timeLeft]);

  const bonk = (i: number) => {
    if (timeLeft > 0 && i === pest) {
      setScore((s) => s + 15);
      setPest((p) => (p + 1 + Math.floor(Math.random() * 7)) % 9);
    }
  };

  return (
    <div className="flex flex-col items-center gap-3">
      <div className="flex w-full items-center justify-between text-xs font-mono">
        <span style={{ color: theme.accent }}>SAVED {score}</span>
        <span>{timeLeft}s</span>
        <Button size="sm" variant="outline" className="h-7 px-2 text-xs" onClick={() => { setScore(0); setTimeLeft(20); }}>
          <RotateCcw className="h-3 w-3" /> Reset
        </Button>
      </div>
      <div className="grid grid-cols-3 gap-2 rounded-xl border border-emerald-900 p-3" style={{ backgroundColor: theme.bg }}>
        {Array.from({ length: 9 }).map((_, i) => (
          <button
            key={i}
            type="button"
            onClick={() => bonk(i)}
            className="flex h-16 w-16 items-center justify-center rounded-xl text-xs font-bold transition-transform active:scale-90"
            style={{
              backgroundColor: i === pest && timeLeft > 0 ? "#e07a5f" : theme.levels[2] || theme.accent,
              color: "#fff",
            }}
          >
            {i === pest && timeLeft > 0 ? "PEST" : "PINE"}
          </button>
        ))}
      </div>
      <p className="text-[11px] text-muted-foreground">Tap PEST tiles fast to protect your forest</p>
    </div>
  );
}

// 12. Aurora — Sky Rhythm Simon (repeat the glowing northern lights sequence)
export function AuroraSimonGame({ theme, onScore }: GameProps) {
  const colors = ["#4ecdc4", "#a78bfa", "#34d399", "#38bdf8"];
  const [seq, setSeq] = useState<number[]>([0]);
  const [step, setStep] = useState(0);
  const [lit, setLit] = useState<number | null>(null);
  const [showing, setShowing] = useState(false);
  const [score, setScore] = useState(0);

  useEffect(() => {
    if (score > 0) onScore(score);
  }, [score, onScore]);

  useEffect(() => {
    setShowing(true);
    let i = 0;
    const t = setInterval(() => {
      if (i >= seq.length) {
        setLit(null);
        setShowing(false);
        clearInterval(t);
        return;
      }
      setLit(seq[i]);
      setTimeout(() => setLit(null), 320);
      i++;
    }, 520);
    return () => clearInterval(t);
  }, [seq]);

  const press = (idx: number) => {
    if (showing) return;
    setLit(idx);
    setTimeout(() => setLit(null), 180);
    if (idx === seq[step]) {
      if (step + 1 === seq.length) {
        setScore((s) => s + seq.length * 10);
        setStep(0);
        setSeq((prev) => [...prev, Math.floor(Math.random() * 4)]);
      } else {
        setStep((s) => s + 1);
      }
    } else {
      setStep(0);
      setSeq([Math.floor(Math.random() * 4)]);
    }
  };

  return (
    <div className="flex flex-col items-center gap-3">
      <div className="flex w-64 items-center justify-between text-xs font-mono">
        <span style={{ color: theme.accent }}>LENGTH {seq.length}</span>
        <span>SCORE {score}</span>
      </div>
      <div className="grid grid-cols-2 gap-3 rounded-xl border border-indigo-400/20 p-4" style={{ backgroundColor: theme.bg }}>
        {colors.map((c, i) => (
          <button
            key={i}
            type="button"
            onClick={() => press(i)}
            className="h-20 w-24 rounded-xl transition-all"
            style={{
              backgroundColor: c,
              opacity: lit === i ? 1 : 0.35,
              boxShadow: lit === i ? `0 0 20px ${c}` : undefined,
            }}
          />
        ))}
      </div>
      <p className="text-[11px] text-muted-foreground">
        {showing ? "Watch the aurora ribbons…" : "Repeat the glowing sequence!"}
      </p>
    </div>
  );
}
