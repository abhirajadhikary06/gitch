"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { RotateCcw } from "lucide-react";
import { Button } from "@/components/ui/button";
import type { GameProps } from "./types";

// 1. Classic GitHub — Commit Push Sprint (mash Space / click PUSH before CI closes)
export function ClassicPushGame({ theme, onScore }: GameProps) {
  const [commits, setCommits] = useState(0);
  const [timeLeft, setTimeLeft] = useState(12);
  const [running, setRunning] = useState(false);

  useEffect(() => {
    if (commits > 0) onScore(commits * 10);
  }, [commits, onScore]);

  useEffect(() => {
    if (!running || timeLeft <= 0) return;
    const t = setInterval(() => setTimeLeft((v) => Math.max(0, v - 1)), 1000);
    return () => clearInterval(t);
  }, [running, timeLeft]);

  const push = useCallback(() => {
    if (timeLeft <= 0) return;
    if (!running) setRunning(true);
    setCommits((c) => c + 1);
  }, [running, timeLeft]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.code === "Space") {
        e.preventDefault();
        push();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [push]);

  const reset = () => {
    setCommits(0);
    setTimeLeft(12);
    setRunning(false);
  };

  const progress = Math.min(100, (commits / 45) * 100);
  return (
    <div className="flex w-full max-w-sm flex-col gap-3">
      <div className="flex items-center justify-between text-xs font-mono">
        <span style={{ color: theme.accent }}>PUSHED {commits}</span>
        <span>{timeLeft}s</span>
        <Button size="sm" variant="outline" className="h-7 px-2 text-xs" onClick={reset}>
          <RotateCcw className="h-3 w-3" /> Reset
        </Button>
      </div>
      <div className="rounded-xl border border-white/10 p-4 space-y-3" style={{ backgroundColor: theme.bg }}>
        <div className="h-4 w-full overflow-hidden rounded-full" style={{ backgroundColor: theme.empty }}>
          <div
            className="h-full rounded-full transition-all duration-75"
            style={{ width: `${progress}%`, backgroundColor: theme.accent }}
          />
        </div>
        <div className="grid grid-cols-10 gap-1">
          {Array.from({ length: 30 }).map((_, i) => (
            <div
              key={i}
              className="h-3 rounded-[2px] transition-colors"
              style={{ backgroundColor: i < commits ? theme.levels[i % theme.levels.length] : theme.empty }}
            />
          ))}
        </div>
        <Button
          className="w-full h-11 font-mono font-bold text-sm"
          disabled={timeLeft <= 0}
          onClick={push}
        >
          {timeLeft <= 0 ? `DONE — ${commits} commits` : "PUSH COMMIT (Space)"}
        </Button>
      </div>
    </div>
  );
}

// 2. Minimal — Zen Timing Ring (click / Space when ring hits the sweet spot)
export function MinimalZenGame({ theme, onScore }: GameProps) {
  const [radius, setRadius] = useState(100);
  const [score, setScore] = useState(0);
  const [streak, setStreak] = useState(0);
  const [feedback, setFeedback] = useState("Tap when ring aligns");
  const dirRef = useRef(-1);

  useEffect(() => {
    if (score > 0) onScore(score);
  }, [score, onScore]);

  useEffect(() => {
    const t = setInterval(() => {
      setRadius((r) => {
        const next = r + dirRef.current * (1.8 + Math.min(streak * 0.25, 2.5));
        if (next <= 28) {
          dirRef.current = 1;
          return 28;
        }
        if (next >= 100) {
          dirRef.current = -1;
          return 100;
        }
        return next;
      });
    }, 16);
    return () => clearInterval(t);
  }, [streak]);

  const strike = useCallback(() => {
    const diff = Math.abs(radius - 52);
    if (diff <= 8) {
      setStreak((s) => s + 1);
      setScore((sc) => sc + 25);
      setFeedback("Perfect");
    } else if (diff <= 16) {
      setStreak((s) => s + 1);
      setScore((sc) => sc + 10);
      setFeedback("Close");
    } else {
      setStreak(0);
      setFeedback("Missed — breathe & try again");
    }
  }, [radius]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.code === "Space") {
        e.preventDefault();
        strike();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [strike]);

  return (
    <div className="flex flex-col items-center gap-3">
      <div className="flex w-64 items-center justify-between text-xs font-mono">
        <span style={{ color: theme.accent }}>SCORE {score}</span>
        <span>STREAK {streak}</span>
      </div>
      <button
        type="button"
        onClick={strike}
        className="relative flex h-44 w-44 items-center justify-center rounded-2xl border border-white/10"
        style={{ backgroundColor: theme.bg }}
      >
        <span
          className="absolute rounded-full border-2 border-dashed opacity-50"
          style={{ width: 68, height: 68, borderColor: theme.accent }}
        />
        <span
          className="absolute rounded-full border-2 transition-none"
          style={{ width: radius * 1.3, height: radius * 1.3, borderColor: theme.levels[3] || theme.accent }}
        />
        <span className="text-[11px] font-medium text-muted-foreground">{feedback}</span>
      </button>
      <p className="text-[11px] text-muted-foreground">Tap or press Space when solid ring matches dashed ring</p>
    </div>
  );
}

// 3. Neon Glow — Circuit Snake
export function NeonSnakeGame({ theme, onScore }: GameProps) {
  const SIZE = 12;
  const [snake, setSnake] = useState<[number, number][]>([[5, 6], [4, 6], [3, 6]]);
  const [food, setFood] = useState<[number, number]>([8, 6]);
  const [alive, setAlive] = useState(true);
  const [score, setScore] = useState(0);
  const dirRef = useRef<[number, number]>([1, 0]);

  useEffect(() => {
    if (score > 0) onScore(score);
  }, [score, onScore]);

  const spawnFood = useCallback((body: [number, number][]): [number, number] => {
    const used = new Set(body.map(([x, y]) => `${x},${y}`));
    for (let i = 0; i < 100; i++) {
      const fx = Math.floor(Math.random() * SIZE);
      const fy = Math.floor(Math.random() * SIZE);
      if (!used.has(`${fx},${fy}`)) return [fx, fy];
    }
    return [0, 0];
  }, []);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const k = e.key.toLowerCase();
      const [dx, dy] = dirRef.current;
      if ((k === "arrowup" || k === "w") && dy !== 1) dirRef.current = [0, -1];
      else if ((k === "arrowdown" || k === "s") && dy !== -1) dirRef.current = [0, 1];
      else if ((k === "arrowleft" || k === "a") && dx !== 1) dirRef.current = [-1, 0];
      else if ((k === "arrowright" || k === "d") && dx !== -1) dirRef.current = [1, 0];
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  useEffect(() => {
    if (!alive) return;
    const t = setInterval(() => {
      setSnake((prev) => {
        const [hx, hy] = prev[0];
        const [dx, dy] = dirRef.current;
        const nx = (hx + dx + SIZE) % SIZE;
        const ny = (hy + dy + SIZE) % SIZE;
        if (prev.some(([px, py]) => px === nx && py === ny)) {
          setAlive(false);
          return prev;
        }
        const next: [number, number][] = [[nx, ny], ...prev];
        if (nx === food[0] && ny === food[1]) {
          setScore((s) => s + 10);
          setFood(spawnFood(next));
        } else {
          next.pop();
        }
        return next;
      });
    }, 150);
    return () => clearInterval(t);
  }, [alive, food, spawnFood]);

  const reset = () => {
    dirRef.current = [1, 0];
    setSnake([[5, 6], [4, 6], [3, 6]]);
    setFood([8, 6]);
    setAlive(true);
    setScore(0);
  };

  const bodySet = new Set(snake.map(([x, y]) => `${x},${y}`));
  return (
    <div className="flex flex-col items-center gap-3">
      <div className="flex w-full items-center justify-between text-xs font-mono">
        <span style={{ color: theme.accent }}>SCORE {score}</span>
        {!alive && <span className="text-red-400">SHORT-CIRCUIT</span>}
        <Button size="sm" variant="outline" className="h-7 px-2 text-xs" onClick={reset}>
          <RotateCcw className="h-3 w-3" /> Restart
        </Button>
      </div>
      <div
        className="grid gap-1 rounded-xl border border-white/10 p-3"
        style={{ backgroundColor: theme.bg, gridTemplateColumns: `repeat(${SIZE}, minmax(0, 1fr))` }}
      >
        {Array.from({ length: SIZE * SIZE }).map((_, i) => {
          const x = i % SIZE;
          const y = Math.floor(i / SIZE);
          const key = `${x},${y}`;
          const head = x === snake[0][0] && y === snake[0][1];
          const isFood = x === food[0] && y === food[1];
          const isBody = bodySet.has(key);
          return (
            <div
              key={key}
              className="h-5 w-5 rounded-[4px]"
              style={{
                backgroundColor: head ? "#76ff03" : isBody ? theme.accent : isFood ? "#e040fb" : theme.empty,
                boxShadow: head || isFood ? `0 0 8px ${isFood ? "#e040fb" : "#76ff03"}` : undefined,
              }}
            />
          );
        })}
      </div>
      <p className="text-[11px] text-muted-foreground">Arrows / WASD to steer the neon circuit</p>
    </div>
  );
}

// 4. Retro Pixel — 8-Bit Asteroid Dodger
export function RetroDodgerGame({ theme, onScore }: GameProps) {
  const W = 9;
  const H = 9;
  const [ship, setShip] = useState(4);
  const [rocks, setRocks] = useState<[number, number][]>([[2, 0], [6, 2]]);
  const [score, setScore] = useState(0);
  const [alive, setAlive] = useState(true);

  useEffect(() => {
    if (score > 0) onScore(score);
  }, [score, onScore]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const k = e.key.toLowerCase();
      if (k === "arrowleft" || k === "a") setShip((x) => Math.max(0, x - 1));
      else if (k === "arrowright" || k === "d") setShip((x) => Math.min(W - 1, x + 1));
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  useEffect(() => {
    if (!alive) return;
    const t = setInterval(() => {
      setRocks((prev) => {
        const moved = prev.map(([rx, ry]): [number, number] => [rx, ry + 1]).filter(([, ry]) => ry < H);
        if (Math.random() < 0.7) {
          moved.push([Math.floor(Math.random() * W), 0]);
        }
        if (moved.some(([rx, ry]) => ry === H - 1 && rx === ship)) {
          setAlive(false);
        } else {
          setScore((s) => s + 5);
        }
        return moved;
      });
    }, 240);
    return () => clearInterval(t);
  }, [alive, ship]);

  const reset = () => {
    setShip(4);
    setRocks([[2, 0], [6, 2]]);
    setScore(0);
    setAlive(true);
  };

  const rockSet = new Set(rocks.map(([x, y]) => `${x},${y}`));
  return (
    <div className="flex flex-col items-center gap-3">
      <div className="flex w-full items-center justify-between text-xs font-mono">
        <span style={{ color: theme.accent }}>SCORE {score}</span>
        {!alive && <span className="text-red-400">GAME OVER</span>}
        <Button size="sm" variant="outline" className="h-7 px-2 text-xs" onClick={reset}>
          <RotateCcw className="h-3 w-3" /> Retry
        </Button>
      </div>
      <div
        className="grid gap-1 rounded-lg border-2 border-indigo-400/50 p-2.5"
        style={{ backgroundColor: theme.bg, gridTemplateColumns: `repeat(${W}, minmax(0, 1fr))` }}
      >
        {Array.from({ length: W * H }).map((_, i) => {
          const x = i % W;
          const y = Math.floor(i / W);
          const isShip = y === H - 1 && x === ship;
          const isRock = rockSet.has(`${x},${y}`);
          return (
            <button
              key={i}
              type="button"
              onClick={() => setShip(x)}
              className="h-6 w-6"
              style={{ backgroundColor: isShip ? "#ffeb3b" : isRock ? "#ef4444" : theme.empty }}
            />
          );
        })}
      </div>
      <p className="text-[11px] text-muted-foreground">Left / Right arrows (or tap column) to dodge asteroids</p>
    </div>
  );
}

// 5. Terminal Green — CLI Speedrun
const CLI_CMDS = [
  "git commit -m fix",
  "git push origin main",
  "npm run build",
  "pytest -q",
  "docker compose up",
  "redis-cli ping",
  "curl /health",
  "git diff --stat",
];

export function TerminalTyperGame({ theme, onScore }: GameProps) {
  const [target, setTarget] = useState(CLI_CMDS[0]);
  const [input, setInput] = useState("");
  const [score, setScore] = useState(0);
  const [timeLeft, setTimeLeft] = useState(30);

  useEffect(() => {
    if (score > 0) onScore(score);
  }, [score, onScore]);

  useEffect(() => {
    if (timeLeft <= 0) return;
    const t = setInterval(() => setTimeLeft((v) => Math.max(0, v - 1)), 1000);
    return () => clearInterval(t);
  }, [timeLeft]);

  const submit = (e: React.FormEvent) => {
    e.preventDefault();
    if (timeLeft <= 0) return;
    if (input.trim() === target) {
      setScore((s) => s + target.length * 5);
      setInput("");
      setTarget(CLI_CMDS[Math.floor(Math.random() * CLI_CMDS.length)]);
    }
  };

  const reset = () => {
    setScore(0);
    setInput("");
    setTimeLeft(30);
    setTarget(CLI_CMDS[Math.floor(Math.random() * CLI_CMDS.length)]);
  };

  return (
    <form onSubmit={submit} className="flex w-full max-w-sm flex-col gap-3">
      <div className="flex items-center justify-between text-xs font-mono">
        <span style={{ color: theme.accent }}>UPTIME XP {score}</span>
        <span>{timeLeft}s</span>
        <Button type="button" size="sm" variant="outline" className="h-7 px-2 text-xs" onClick={reset}>
          <RotateCcw className="h-3 w-3" /> Reset
        </Button>
      </div>
      <div className="rounded-xl border border-emerald-500/30 p-4 font-mono" style={{ backgroundColor: theme.bg, color: theme.accent }}>
        <div className="text-[11px] opacity-60">$ run:</div>
        <div className="mt-1 text-base font-bold">{target}</div>
      </div>
      <input
        value={input}
        onChange={(e) => setInput(e.target.value)}
        placeholder="Type command + Enter…"
        disabled={timeLeft <= 0}
        autoFocus
        className="h-10 rounded-lg border border-border/60 bg-secondary/40 px-3 font-mono text-xs focus:border-primary/60 focus:outline-none"
      />
    </form>
  );
}

// 6. Monochrome — Film Shutter Focus (stop the needle in the sweet spot)
export function MonochromeShutterGame({ theme, onScore }: GameProps) {
  const [pos, setPos] = useState(0);
  const [score, setScore] = useState(0);
  const [shots, setShots] = useState(0);
  const [msg, setMsg] = useState("Click SNAP in the white zone");
  const dirRef = useRef(1);

  useEffect(() => {
    if (score > 0) onScore(score);
  }, [score, onScore]);

  useEffect(() => {
    const t = setInterval(() => {
      setPos((p) => {
        const next = p + dirRef.current * 2.8;
        if (next >= 100) {
          dirRef.current = -1;
          return 100;
        }
        if (next <= 0) {
          dirRef.current = 1;
          return 0;
        }
        return next;
      });
    }, 16);
    return () => clearInterval(t);
  }, []);

  const snap = () => {
    setShots((s) => s + 1);
    const diff = Math.abs(pos - 50);
    if (diff <= 8) {
      setScore((s) => s + 40);
      setMsg("Razor sharp exposure!");
    } else if (diff <= 18) {
      setScore((s) => s + 15);
      setMsg("Good frame");
    } else {
      setMsg("Out of focus");
    }
  };

  return (
    <div className="flex w-full max-w-sm flex-col gap-3">
      <div className="flex items-center justify-between text-xs font-mono">
        <span className="text-white">EXPOSURE {score}</span>
        <span>SHOT #{shots}</span>
      </div>
      <div className="rounded-xl border border-white/20 p-4 space-y-4" style={{ backgroundColor: "#000" }}>
        <div className="relative h-6 w-full overflow-hidden rounded-full bg-neutral-800">
          <div className="absolute top-0 bottom-0 left-[42%] w-[16%] bg-white/30" />
          <div
            className="absolute top-0 bottom-0 w-1.5 bg-white shadow"
            style={{ left: `calc(${pos}% - 3px)` }}
          />
        </div>
        <div className="text-center font-mono text-xs text-neutral-300">{msg}</div>
        <Button className="w-full bg-white text-black hover:bg-neutral-200 font-mono font-bold" onClick={snap}>
          SNAP SHUTTER
        </Button>
      </div>
    </div>
  );
}
