import type { ReactNode } from "react";

interface StatePanelProps {
  title: string;
  message: string;
  action?: ReactNode;
  tone?: "neutral" | "error";
}

export function StatePanel({ title, message, action, tone = "neutral" }: StatePanelProps) {
  return (
    <div className={`state-panel ${tone === "error" ? "state-panel-error" : ""}`} role={tone === "error" ? "alert" : undefined}>
      <div>
        <h2>{title}</h2>
        <p>{message}</p>
      </div>
      {action}
    </div>
  );
}

export function LoadingRows({ rows = 5 }: { rows?: number }) {
  return (
    <div className="loading-list" aria-label="Loading applications" aria-busy="true">
      {Array.from({ length: rows }, (_, index) => (
        <div className="loading-row" key={index}>
          <span className="skeleton skeleton-wide" />
          <span className="skeleton skeleton-medium" />
          <span className="skeleton skeleton-short" />
        </div>
      ))}
    </div>
  );
}
