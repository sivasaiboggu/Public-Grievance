"use client";

import "../../../packages/tokens/portal.css";
import React from "react";
import Link from "next/link";

export default function GlobalError({
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  return (
    <html lang="en">
      <body
        style={{
          margin: 0,
          fontFamily: "system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif",
          backgroundColor: "var(--palette-grey-wash)",
          color: "var(--palette-charcoal)",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          minHeight: "100vh",
        }}
      >
        <div
          style={{
            maxWidth: "480px",
            padding: "32px 24px",
            backgroundColor: "var(--palette-white)",
            borderRadius: "8px",
            border: "1px solid var(--palette-grey-line)",
            textAlign: "center",
            boxShadow: "0 1px 3px rgba(0,0,0,0.05)",
          }}
        >
          <h1 style={{ fontSize: "1.25rem", fontWeight: 600, margin: "0 0 8px 0" }}>
            Something went wrong on this page.
          </h1>
          <p style={{ fontSize: "0.9375rem", color: "var(--palette-grey)", margin: "0 0 24px 0", lineHeight: 1.5 }}>
            We encountered a problem while displaying this page. Try reloading or return home.
          </p>
          <div style={{ display: "flex", gap: "12px", justifyContent: "center" }}>
            <button
              onClick={() => reset()}
              style={{
                backgroundColor: "var(--palette-royal)",
                color: "var(--palette-white)",
                padding: "8px 16px",
                borderRadius: "6px",
                border: "none",
                fontWeight: 500,
                fontSize: "0.875rem",
                cursor: "pointer",
              }}
            >
              Try again
            </button>
            <Link
              href="/"
              style={{
                color: "var(--palette-charcoal)",
                padding: "8px 16px",
                borderRadius: "6px",
                border: "1px solid var(--palette-grey-line)",
                textDecoration: "none",
                fontWeight: 500,
                fontSize: "0.875rem",
              }}
            >
              Go back home
            </Link>
          </div>
        </div>
      </body>
    </html>
  );
}
