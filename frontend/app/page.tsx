import Link from "next/link";
import { ArrowRight, Sparkles } from "lucide-react";

export default function LandingPage() {
  return (
    <div className="min-h-screen flex flex-col">
      {/* Nav */}
      <header className="border-b border-border/50 backdrop-blur sticky top-0 z-50 bg-background/80">
        <div className="mx-auto max-w-6xl flex items-center justify-between px-6 h-14">
          <div className="flex items-center gap-2 font-semibold tracking-tight">
            <span className="inline-flex h-7 w-7 items-center justify-center rounded-md bg-primary text-primary-foreground text-sm font-bold">
              G
            </span>
            Gitch
          </div>
          <nav className="flex items-center gap-4 text-sm text-muted-foreground">
            <Link
              href="/studio"
              className="inline-flex items-center gap-1.5 rounded-md bg-primary px-3 py-1.5 text-primary-foreground font-medium hover:bg-primary/90 transition-colors"
            >
              Open Studio
              <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </nav>
        </div>
      </header>

      {/* Hero */}
      <section className="relative flex-1 overflow-hidden">
        <div className="absolute inset-0 studio-grid opacity-40" />
        <div className="absolute inset-0 bg-gradient-to-b from-transparent via-background/50 to-background" />
        <div className="relative mx-auto max-w-6xl px-6 pt-24 pb-20 text-center">
          <div className="inline-flex items-center gap-2 rounded-full border border-border bg-card/50 px-3 py-1 text-xs text-muted-foreground mb-6">
            <Sparkles className="h-3.5 w-3.5 text-primary" />
            Your contributions. Your colors. Your style.
          </div>
          <h1 className="text-4xl sm:text-5xl md:text-6xl font-bold tracking-tight leading-[1.1] max-w-3xl mx-auto">
            Make your GitHub graph{" "}
            <span className="bg-gradient-to-r from-emerald-400 to-cyan-400 bg-clip-text text-transparent">
              beautiful
            </span>
          </h1>
          <p className="mt-6 text-lg text-muted-foreground max-w-xl mx-auto">
            Gitch is a design studio for developer contribution visualizations.
            Customize themes, export SVG & PNG, and embed live heatmaps in your README.
          </p>
          <div className="mt-10 flex flex-wrap items-center justify-center gap-3">
            <Link
              href="/studio"
              className="inline-flex items-center gap-2 rounded-lg bg-primary px-6 py-3 text-primary-foreground font-semibold hover:bg-primary/90 transition-colors shadow-lg shadow-primary/20"
            >
              Create Your Heatmap
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>

          {/* Decorative heatmap preview */}
          <div className="mt-16 mx-auto max-w-3xl rounded-xl border border-border bg-card/60 p-6 shadow-2xl backdrop-blur">
            <div className="flex gap-1 justify-center flex-wrap opacity-90">
              {Array.from({ length: 52 * 7 }).map((_, i) => {
                const level = Math.floor(Math.random() * 5);
                const colors = ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"];
                return (
                  <div
                    key={i}
                    className="h-2.5 w-2.5 rounded-[2px]"
                    style={{ backgroundColor: colors[level] }}
                  />
                );
              })}
            </div>
            <p className="mt-4 text-xs text-muted-foreground">
              Live preview · Classic GitHub theme · Your data, your design
            </p>
          </div>
        </div>
      </section>
    </div>
  );
}
