import { cn } from "@/lib/utils";

interface GitchLogoProps {
  size?: number;
  className?: string;
}

export function GitchLogo({ size = 28, className }: GitchLogoProps) {
  return (
    // eslint-disable-next-line @next/next/no-img-element
    <img
      src="/logo.jpg"
      alt="gitch logo"
      width={size}
      height={size}
      className={cn(
        "shrink-0 rounded-lg object-cover select-none",
        className
      )}
      style={{ width: size, height: size }}
    />
  );
}
