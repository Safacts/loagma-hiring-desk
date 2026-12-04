import type { Stage } from "../types/api";

const outcomeClass: Record<string, string> = {
  hired: "stage-hired",
  rejected: "stage-rejected",
  withdrawn: "stage-withdrawn",
};

export function StageBadge({ stage }: { stage: Stage }) {
  const className = stage.terminal_outcome ? outcomeClass[stage.terminal_outcome] ?? "stage-terminal" : "stage-active";
  return <span className={`stage-badge ${className}`}>{stage.name}</span>;
}
