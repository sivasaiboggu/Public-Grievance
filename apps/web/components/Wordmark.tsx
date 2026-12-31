import React from "react";
import Link from "next/link";

interface WordmarkProps {
  href?: string;
  size?: number;
  inverted?: boolean;
}

export function GridMarkIcon({ size = 20, color = "var(--primary)" }: { size?: number; color?: string }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill={color} aria-hidden="true">
      <path d="M2 4L12 1l10 3v8q0 7-10 11Q2 19 2 12Z"/>
      <path fill={color==="#FFFFFF"?"var(--primary)":"var(--bg-surface)"} d="M6 6h5v5H6zm7 0h5v5h-5zm-7 7h5v5l-5-3z"/>
      <path fill="none" stroke={color==="#FFFFFF"?"var(--primary)":"var(--bg-surface)"} strokeWidth="1.8" d="m13 15 1.5 1.5L19 12"/>
    </svg>
  );
}

export function Wordmark({ href, size = 20, inverted = false }: WordmarkProps) {
  const content = (
    <span className="brand-wrap" style={{ display: "inline-flex", alignItems: "center", gap: "8px" }}>
      <GridMarkIcon size={size} color={inverted ? "#FFFFFF" : "var(--primary)"} />
      <span className="brand-title" style={{ color: inverted ? "#FFFFFF" : "var(--text-ink)" }}>
        <strong>Grievance</strong>
        <span>Grid</span>
      </span>
      <small style={{fontSize:"0.7rem",fontWeight:700,color:inverted?"var(--text-inverse)":"var(--primary-text)"}}>Academic demonstration</small>
    </span>
  );

  if (href) {
    return (
      <Link href={href} style={{ textDecoration: "none" }}>
        {content}
      </Link>
    );
  }

  return content;
}
