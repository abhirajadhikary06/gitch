import Link from "next/link";
import { ArrowRight, Palette, Code2, Share2, Sparkles } from "lucide-react";

export default function LandingPage() {
  return (
    <div className="min-h-screen">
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
            <a href="#features" className="hover:text-foreground transition-colors">Features</a>
            <a href="#themes" className="hover:text-foreground transition-colors">Themes</a>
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
      <section className="relative overflow-hidden">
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
            <a
              href="#themes"
              className="inline-flex items-center gap-2 rounded-lg border border-border bg-card px-6 py-3 font-medium hover:bg-accent transition-colors"
            >
              Browse Themes
            </a>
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

      {/* Features */}
      <section id="features" className="border-t border-border/50 py-20">
        <div className="mx-auto max-w-6xl px-6">
          <h2 className="text-2xl font-bold tracking-tight text-center mb-12">
            Built for developers who care about craft
          </h2>
          <div className="grid md:grid-cols-3 gap-6">
            {[
              {
                icon: Palette,
                title: "16+ Distinct Themes",
                body: "Neon Glow, Terminal Green, Cyberpunk, Aurora, Glassmorphism — each with its own visual identity, not just a color swap.",
              },
              {
                icon: Code2,
                title: "SVG Generation Engine",
                body: "Server-side SVG rendering. Lightweight, valid, and GitHub README compatible. Dynamic public endpoints that stay up to date.",
              },
              {
                icon: Share2,
                title: "One-Click Embed",
                body: "Copy a Markdown snippet and drop it into your README. PNG export, saved designs, and public share links included.",
              },
            ].map((f) => (
              <div
                key={f.title}
                className="rounded-xl border border-border bg-card/40 p-6 hover:border-primary/30 transition-colors"
              >
                <div className="inline-flex h-10 w-10 items-center justify-center rounded-lg bg-primary/10 text-primary mb-4">
                  <f.icon className="h-5 w-5" />
                </div>
                <h3 className="font-semibold mb-2">{f.title}</h3>
                <p className="text-sm text-muted-foreground leading-relaxed">{f.body}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Themes preview */}
      <section id="themes" className="border-t border-border/50 py-20 bg-card/20">
        <div className="mx-auto max-w-6xl px-6">
          <h2 className="text-2xl font-bold tracking-tight text-center mb-4">
            Themes with personality
          </h2>
          <p className="text-center text-muted-foreground mb-10 max-w-lg mx-auto">
            From classic GitHub green to cyberpunk neon — pick a style that matches your aesthetic.
          </p>
          <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 gap-3">
            {[
              { name: "Classic", colors: ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"] },
              { name: "Neon Glow", colors: ["#12121a", "#1a1a2e", "#e040fb", "#00e5ff", "#76ff03"] },
              { name: "Terminal", colors: ["#0f1a0f", "#1a3a1a", "#2d5a2d", "#4a9a4a", "#00ff41"] },
              { name: "Cyberpunk", colors: ["#1a0a2e", "#2d1b4e", "#ff00aa", "#00f0ff", "#f0ff00"] },
              { name: "Ocean", colors: ["#0d2137", "#0e4d64", "#14919b", "#0ad4d4", "#7ef9ff"] },
              { name: "Sunset", colors: ["#2a1515", "#4a1c1c", "#c44536", "#e07a5f", "#f2cc8f"] },
              { name: "Pastel", colors: ["#f5ebe0", "#e8d5c4", "#c9b1bd", "#a7c5bd", "#8fb8a8"] },
              { name: "Aurora", colors: ["#12182a", "#1a2744", "#2d5a4a", "#4ecdc4", "#a78bfa"] },
            ].map((t) => (
              <div
                key={t.name}
                className="rounded-lg border border-border bg-card/50 p-3 hover:border-primary/40 transition-colors"
              >
                <div className="flex gap-1 mb-2">
                  {t.colors.map((c, i) => (
                    <div key={i} className="h-5 flex-1 rounded-sm" style={{ backgroundColor: c }} />
                  ))}
                </div>
                <p className="text-xs font-medium text-muted-foreground">{t.name}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* How it works */}
      <section className="border-t border-border/50 py-20">
        <div className="mx-auto max-w-6xl px-6">
          <h2 className="text-2xl font-bold tracking-tight text-center mb-12">How it works</h2>
          <div className="grid md:grid-cols-4 gap-6 text-center">
            {[
              { step: "1", title: "Enter username", body: "Fetch your real GitHub contribution history." },
              { step: "2", title: "Pick a theme", body: "Choose from 16+ styles or customize colors." },
              { step: "3", title: "Tweak & preview", body: "Live preview updates as you change settings." },
              { step: "4", title: "Export & embed", body: "SVG, PNG, or Markdown for your README." },
            ].map((s) => (
              <div key={s.step}>
                <div className="mx-auto mb-3 flex h-10 w-10 items-center justify-center rounded-full bg-primary/15 text-primary font-bold">
                  {s.step}
                </div>
                <h3 className="font-semibold mb-1">{s.title}</h3>
                <p className="text-sm text-muted-foreground">{s.body}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* CTA */}
      <section className="border-t border-border/50 py-20">
        <div className="mx-auto max-w-2xl px-6 text-center">
          <h2 className="text-3xl font-bold tracking-tight mb-4">
            Ready to restyle your graph?
          </h2>
          <p className="text-muted-foreground mb-8">
            Free to use. Real contribution data. No account required to start.
          </p>
          <Link
            href="/studio"
            className="inline-flex items-center gap-2 rounded-lg bg-primary px-8 py-3.5 text-primary-foreground font-semibold hover:bg-primary/90 transition-colors shadow-lg shadow-primary/20"
          >
            Open the Studio
            <ArrowRight className="h-4 w-4" />
          </Link>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-border/50 py-8">
        <div className="mx-auto max-w-6xl px-6 flex flex-col sm:flex-row items-center justify-between gap-4 text-sm text-muted-foreground">
          <div className="flex items-center gap-2">
            <span className="inline-flex h-5 w-5 items-center justify-center rounded bg-primary text-primary-foreground text-[10px] font-bold">
              G
            </span>
            Gitch — contribution heatmaps, reimagined.
          </div>
          <p>Built for developers · Open source friendly</p>
        </div>
      </footer>
    </div>
  );
}
