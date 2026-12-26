import Link from "next/link";
import { Landmark, Waves } from "lucide-react";

export function GridMarkIcon({
  size = 44,
  color = "currentColor",
}: {
  size?: number;
  color?: string;
}) {
  return (
    <span
      aria-hidden
      className="seal"
      style={{ width: size, height: size, color }}
    >
      <Landmark size={size * 0.57} strokeWidth={1.65} />
      <Waves size={size * 0.54} />
    </span>
  );
}

export function Wordmark({
  href = "/",
  size = 48,
  inverted = false,
}: {
  href?: string;
  size?: number;
  inverted?: boolean;
}) {
  return (
    <Link
      className="civic-brand"
      href={href}
      style={inverted ? { color: "white" } : undefined}
    >
      <GridMarkIcon size={Math.max(size, 40)} />
      <span>
        GrievanceGrid<small>Municipal services</small>
      </span>
    </Link>
  );
}
