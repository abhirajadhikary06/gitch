import Link from "next/link";
import {
  ArrowRight,
  Calendar,
  Code2,
  Flame,
  GitBranch,
  Sparkles,
  Terminal,
  Trophy,
  Wand2,
  Zap,
} from "lucide-react";

const GREEN_LEVELS = ["#0c1a12", "#0f3d24", "#156d3b", "#1fa653", "#4ade80"];

// Deterministic pattern so server & client render identically
function getDemoLevel(index: number): number {
  const row = index % 7;
  const col = Math.floor(index / 7);
  const wave = Math.sin(col * 0.45 + row * 0.85) + Math.cos(col * 0.22 - row * 0.5);
  const hash = ((col * 37 + row * 17) % 11) / 11;
  const score = wave * 0.5 + hash * 1.4;
  if (score < 0.45) return 0;
  if (score < 0.85) return 1;
  if (score < 1.2) return 2;
  if (score < 1.55) return 3;
  return 4;
}

const NOTIFICATIONS = [
  {
    title: "Streak Alert",
    time: "Now",
    text: "14 green days in a row. Your README is glowing.",
  },
  {
    title: "New Peak Day",
    time: "2h",
    text: "42 contributions on Tuesday. Keep pushing.",
  },
  {
    title: "Auto-Cached SVG",
    time: "1d",
    text: "Live embed refreshed cleanly for GitHub.",
  },
];

export default function LandingPage() {
  return (
    <div className="min-h-screen flex flex-col overflow-x-hidden bg-[#030705] text-white selection:bg-emerald-500/30 selection:text-emerald-100">
      {/* Top Navbar */}
      <header className="sticky top-0 z-50 shrink-0 bg-[#030705]/75 backdrop-blur-md">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-6">
          <Link href="/" className="flex items-center gap-2.5 group">
            <span className="grid h-8 w-8 grid-cols-2 gap-0.5 rounded-lg border border-emerald-400/30 bg-emerald-950/70 p-1.5 shadow-sm shadow-emerald-500/20">
              <span className="rounded-[2px] bg-emerald-700" />
              <span className="rounded-[2px] bg-emerald-500" />
              <span className="rounded-[2px] bg-emerald-400" />
              <span className="rounded-[2px] bg-emerald-200" />
            </span>
            <span className="text-base font-bold tracking-tight">gitch</span>
          </Link>

          <nav className="flex items-center gap-6 text-sm text-emerald-100/75">
            <Link
              href="/studio"
              className="hidden sm:inline underline decoration-emerald-500/40 underline-offset-4 hover:text-white hover:decoration-emerald-400 transition-colors"
            >
              Features
            </Link>
            <Link
              href="/studio"
              className="inline-flex items-center gap-1.5 underline decoration-emerald-400/60 underline-offset-4 font-medium text-emerald-300 hover:text-emerald-200 transition-colors"
            >
              Open Studio
              <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </nav>
        </div>
      </header>

      {/* Hero Section */}
      <section className="relative flex flex-1 flex-col justify-center overflow-x-clip py-6 sm:py-8">
        {/* Ambient green spotlight */}
        <div
          className="pointer-events-none absolute left-1/2 top-[58%] h-[620px] w-[960px] -translate-x-1/2 -translate-y-1/2 rounded-full opacity-35 blur-3xl"
          style={{
            background:
              "radial-gradient(circle, rgba(34,197,94,0.45) 0%, rgba(16,185,129,0.18) 45%, transparent 72%)",
          }}
        />

        {/* Hero Copy */}
        <div className="relative z-10 mx-auto max-w-4xl px-6 text-center">
          <p className="text-xs font-medium tracking-wide text-emerald-200/60">
            Built for GitHub READMEs
          </p>
          <h1 className="mt-3 text-4xl font-extrabold tracking-tight leading-[1.08] sm:text-5xl md:text-6xl">
            The contribution graph that
            <br />
            turns commits into{" "}
            <span className="bg-gradient-to-r from-emerald-300 via-green-400 to-lime-300 bg-clip-text text-transparent">
              art
            </span>
          </h1>
          <div className="mt-7 flex justify-center">
            <Link
              href="/studio"
              className="group inline-flex items-center gap-2 rounded-full bg-gradient-to-r from-emerald-500 to-green-500 px-6 py-2.5 text-sm font-semibold text-emerald-950 shadow-lg shadow-emerald-500/30 hover:from-emerald-400 hover:to-green-400 transition-all hover:scale-[1.02]"
            >
              Open Studio
              <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-0.5" />
            </Link>
          </div>
        </div>

        {/* Collage Showcase Stage */}
        <div className="relative mx-auto mt-8 w-full max-w-6xl px-4 sm:mt-10">
          <div className="relative mx-auto flex min-h-[460px] sm:min-h-[510px] items-center justify-center pb-6">
            {/* Floating icon doodles — top left */}
            <div className="pointer-events-none absolute left-[2%] top-[4%] sm:left-[4%] flex h-11 w-11 sm:h-12 sm:w-12 -rotate-12 items-center justify-center rounded-full border-[3px] border-white bg-emerald-500 text-emerald-950 shadow-xl">
              <Code2 className="h-5 w-5" />
            </div>
            <div className="pointer-events-none absolute left-[16%] top-[9%] sm:left-[18%] flex h-9 w-9 rotate-12 items-center justify-center rounded-full border border-emerald-400/30 bg-emerald-950/80 text-emerald-300 shadow-lg">
              <Terminal className="h-4 w-4" />
            </div>

            {/* Floating sticker — bottom left */}
            <div className="pointer-events-none absolute bottom-[8%] left-[1%] sm:left-[2%] z-20 -rotate-12 rounded-xl border-[3px] border-white bg-[#ecfdf5] px-3 py-1.5 sm:px-3.5 sm:py-2 shadow-2xl">
              <div className="text-[10px] sm:text-[11px] font-black leading-none tracking-tight text-emerald-900">
                LIVE README
              </div>
              <div className="mt-0.5 text-[10px] sm:text-[11px] font-black leading-none tracking-tight text-emerald-600">
                SVG EMBED
              </div>
            </div>

            {/* Left stacked notification cards */}
            <div className="pointer-events-none absolute left-[2%] top-[22%] z-10 hidden sm:block w-56 md:w-64 space-y-2.5 lg:left-[6%] lg:w-72">
              <div className="flex items-center gap-1.5 px-1 text-[11px] font-medium text-emerald-200/60">
                <Flame className="h-3 w-3 text-emerald-400" />
                Graph Notifications
              </div>
              {NOTIFICATIONS.map((item, idx) => (
                <div
                  key={item.title}
                  className="flex items-start gap-2.5 rounded-2xl border border-emerald-500/20 bg-[#0b1510]/90 p-3 backdrop-blur-md shadow-xl"
                  style={{ opacity: 1 - idx * 0.16 }}
                >
                  <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-gradient-to-br from-emerald-400 to-green-600 text-emerald-950">
                    {idx === 0 ? (
                      <Flame className="h-4 w-4" />
                    ) : idx === 1 ? (
                      <Zap className="h-4 w-4" />
                    ) : (
                      <GitBranch className="h-4 w-4" />
                    )}
                  </div>
                  <div className="min-w-0 flex-1">
                    <div className="flex items-center justify-between gap-2">
                      <span className="truncate text-xs font-semibold text-white">
                        {item.title}
                      </span>
                      <span className="text-[10px] text-emerald-200/45">{item.time}</span>
                    </div>
                    <p className="mt-0.5 text-[11px] leading-snug text-emerald-100/65">
                      {item.text}
                    </p>
                  </div>
                </div>
              ))}
            </div>

            {/* Center Showcase Device Frame */}
            <div className="relative z-20 w-full max-w-[330px] sm:max-w-[360px] rounded-[2.6rem] border-[6px] border-[#1f3327] bg-[#07100b] shadow-[0_30px_90px_-15px_rgba(34,197,94,0.45)] overflow-hidden">
              {/* Top dynamic notch */}
              <div className="relative bg-gradient-to-b from-emerald-400 via-emerald-500 to-green-700 px-5 pt-3 pb-6">
                <div className="mx-auto mb-4 h-5 w-24 rounded-full bg-black/85" />

                {/* Top mini chips */}
                <div className="flex items-center justify-between">
                  <div className="inline-flex items-center gap-1 rounded-full bg-black/25 px-2.5 py-1 text-[11px] font-semibold text-white backdrop-blur">
                    <Wand2 className="h-3 w-3" />
                    Wizard Lv.6
                  </div>
                  <div className="inline-flex items-center gap-1 rounded-full bg-black/25 px-2.5 py-1 text-[11px] font-semibold text-white backdrop-blur">
                    <Flame className="h-3 w-3 text-lime-200" />
                    14d
                  </div>
                </div>

                {/* Speech bubble */}
                <div className="mt-4 inline-block -rotate-2 rounded-2xl border-2 border-emerald-950/15 bg-white px-3.5 py-2 text-xs font-bold leading-snug text-emerald-950 shadow-lg">
                  Keep shipping green.
                  <br />
                  Your graph loves it.
                </div>

                {/* Mini contribution grid inside banner */}
                <div className="mt-4 rounded-xl bg-black/25 p-2.5 backdrop-blur-sm border border-white/15">
                  <div className="grid grid-flow-col grid-rows-7 gap-[3px] justify-center">
                    {Array.from({ length: 24 * 7 }).map((_, i) => (
                      <span
                        key={i}
                        className="h-[8px] w-[8px] rounded-[2px]"
                        style={{ backgroundColor: GREEN_LEVELS[getDemoLevel(i)] }}
                      />
                    ))}
                  </div>
                </div>
              </div>

              {/* Lower dark app card */}
              <div className="bg-[#080f0b] px-5 pt-4 pb-6">
                <div className="flex items-center justify-between">
                  <div>
                    <div className="text-lg font-bold text-white">Your Year</div>
                    <div className="text-[10px] font-semibold uppercase tracking-wider text-emerald-300/60">
                      Classic Emerald Theme
                    </div>
                  </div>
                  <span className="rounded-lg bg-emerald-500/15 px-2 py-1 font-mono text-xs font-semibold text-emerald-300">
                    2,820
                  </span>
                </div>

                <div className="mt-3.5 space-y-2.5">
                  {[
                    { icon: Flame, label: "Current streak", value: "14 days" },
                    { icon: Calendar, label: "Consistency", value: "91.4% active" },
                    { icon: Zap, label: "Peak day", value: "42 commits" },
                  ].map(({ icon: Icon, label, value }) => (
                    <div
                      key={label}
                      className="flex items-center justify-between rounded-xl border border-emerald-500/15 bg-emerald-950/35 px-3 py-2"
                    >
                      <span className="flex items-center gap-2 text-xs text-emerald-100/80">
                        <Icon className="h-3.5 w-3.5 text-emerald-400" />
                        {label}
                      </span>
                      <span className="font-mono text-xs font-semibold text-emerald-300">
                        {value}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            </div>

            {/* Oversized die-cut green flame sticker behind right side */}
            <div className="pointer-events-none absolute right-[8%] top-[32%] z-10 hidden sm:flex h-32 w-32 md:h-36 md:w-36 lg:right-[13%] rotate-12 items-center justify-center rounded-[2.5rem] border-[6px] border-white bg-gradient-to-br from-lime-300 via-emerald-400 to-green-700 shadow-2xl">
              <Flame className="h-16 w-16 md:h-20 md:w-20 text-emerald-950" strokeWidth={2.2} />
            </div>

            {/* Right floating icon bubbles */}
            <div className="pointer-events-none absolute right-[16%] top-[10%] z-10 flex h-10 w-10 sm:h-11 sm:w-11 -rotate-6 items-center justify-center rounded-full border-2 border-emerald-200/40 bg-emerald-500/20 text-emerald-300 backdrop-blur shadow-lg">
              <Sparkles className="h-5 w-5" />
            </div>
            <div className="pointer-events-none absolute right-[2%] top-[3%] z-10 flex h-12 w-12 sm:h-16 sm:w-16 rotate-6 items-center justify-center rounded-full border-[3px] border-white bg-gradient-to-br from-emerald-400 to-teal-600 text-emerald-950 shadow-2xl">
              <GitBranch className="h-6 w-6 sm:h-7 sm:w-7" />
            </div>

            {/* Tilted white sticker — right */}
            <div className="pointer-events-none absolute right-[1%] top-[29%] sm:right-[3%] z-20 rotate-12 rounded-xl border-[3px] border-white bg-[#f0fdf4] px-3 py-1.5 sm:px-3.5 sm:py-2 shadow-2xl">
              <div className="text-xs sm:text-sm font-black leading-none text-emerald-600">
                16 THEMES
              </div>
              <div className="text-[11px] sm:text-xs font-black leading-tight text-emerald-950">
                NOT JUST 1
              </div>
            </div>

            {/* Bottom-right floating widget card */}
            <div className="pointer-events-none absolute bottom-[4%] right-[2%] z-30 hidden sm:block w-64 md:w-72 rounded-2xl border border-emerald-400/25 bg-[#0c1610]/95 p-4 backdrop-blur-md shadow-[0_20px_50px_rgba(0,0,0,0.65)] lg:right-[8%]">
              <div className="flex items-center gap-1.5 mb-2.5">
                {[0, 1, 2, 3, 4].map((dot) => (
                  <span
                    key={dot}
                    className={`h-2.5 w-2.5 rounded-full ${
                      dot < 4 ? "bg-emerald-400" : "bg-emerald-900"
                    }`}
                  />
                ))}
                <span className="ml-auto font-mono text-[10px] text-emerald-300/70">
                  Lv.6 → Lv.7
                </span>
              </div>
              <div className="flex items-center gap-3">
                <p className="text-xs leading-relaxed text-emerald-50/90">
                  Skipped today? Your streak is getting jealous. Push one clean commit.
                </p>
                <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-xl border border-emerald-400/30 bg-emerald-500/15 text-emerald-300">
                  <Trophy className="h-6 w-6" />
                </div>
              </div>
              <div className="mt-3 h-2 w-full overflow-hidden rounded-full bg-emerald-950">
                <div className="h-full w-[56%] rounded-full bg-gradient-to-r from-emerald-500 to-lime-400" />
              </div>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}
