import { useId } from "react";
import { cn } from "@/lib/utils";

// 7x7 rounded metaball contribution-grid "g" inspired by fluid pixel glyphs
const CELLS: Array<[number, number]> = [
  // Top loop
  [2, 0], [3, 0], [4, 0],
  [1, 1], [4, 1],
  [1, 2], [4, 2],
  // Middle waist
  [2, 3], [3, 3], [4, 3],
  // Right spur / descender stem
  [5, 3],
  [4, 4],
  // Lower loop
  [1, 4],
  [0, 5], [1, 5], [3, 5], [4, 5],
  [1, 6], [2, 6], [4, 6],
];

// Soft diagonal bridges so diagonally adjacent squares fuse like metaballs
const BRIDGES: Array<[number, number]> = [
  [1.5, 0.5], [1.5, 2.5], [0.5, 4.5], [1.5, 5.5], [2.5, 5.5], [3.5, 4.5], [4.5, 3.0],
];

interface GitchLogoProps {
  size?: number;
  className?: string;
}

export function GitchLogo({ size = 28, className }: GitchLogoProps) {
  const uid = useId().replace(/:/g, "");
  const gradId = `gitchGrad-${uid}`;
  const gooId = `gitchGoo-${uid}`;
  const cell = 11;
  const offsetX = 17;
  const offsetY = 11;

  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      width={size}
      height={size}
      viewBox="0 0 100 100"
      className={cn("shrink-0 rounded-lg", className)}
      aria-label="gitch logo"
      role="img"
    >
      <defs>
        <linearGradient id={gradId} x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stopColor="#86efac" />
          <stop offset="45%" stopColor="#22c55e" />
          <stop offset="100%" stopColor="#15803d" />
        </linearGradient>
        <filter id={gooId} x="-15%" y="-15%" width="130%" height="130%">
          <feGaussianBlur in="SourceGraphic" stdDeviation="2.6" result="blur" />
          <feColorMatrix
            in="blur"
            mode="matrix"
            values="1 0 0 0 0  0 1 0 0 0  0 0 1 0 0  0 0 0 20 -9"
            result="goo"
          />
          <feComposite in="SourceGraphic" in2="goo" operator="atop" />
        </filter>
      </defs>

      {/* Dark emerald-tinted background */}
      <rect width="100" height="100" rx="22" fill="#06120b" />
      <rect
        x="1.5"
        y="1.5"
        width="97"
        height="97"
        rx="20.5"
        fill="none"
        stroke="#22c55e"
        strokeOpacity="0.32"
        strokeWidth="3"
      />

      {/* Fluid metaball green glyph */}
      <g filter={`url(#${gooId})`} fill={`url(#${gradId})`}>
        {CELLS.map(([cx, cy], i) => (
          <rect
            key={i}
            x={offsetX + cx * cell}
            y={offsetY + cy * cell}
            width={cell + 0.6}
            height={cell + 0.6}
            rx={3.4}
          />
        ))}
        {BRIDGES.map(([bx, by], i) => (
          <circle
            key={`b-${i}`}
            cx={offsetX + bx * cell + cell / 2}
            cy={offsetY + by * cell + cell / 2}
            r={3.2}
          />
        ))}
      </g>
    </svg>
  );
}
