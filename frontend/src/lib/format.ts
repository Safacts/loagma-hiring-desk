export function formatDate(value: string): string {
  return new Intl.DateTimeFormat("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  }).format(new Date(value));
}

export function formatShortDate(value: string): string {
  return new Intl.DateTimeFormat("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  }).format(new Date(value));
}

export function humanizeKey(value: string): string {
  const labels: Record<string, string> = {
    hardest_production_problem: "What is the hardest production problem you have fixed?",
    why_should_hire: "Why should we hire you?",
    sales_experience: "Sales experience",
    customer_objection_example: "Customer objection example",
  };
  if (labels[value]) return labels[value];
  return value
    .replace(/[_-]+/g, " ")
    .replace(/\b\w/g, (character) => character.toUpperCase());
}

export function humanizeTransition(value: string): string {
  return humanizeKey(value).replace("Reopen", "Reopen");
}

export function isSafeExternalUrl(value: string | null): value is string {
  if (!value) return false;
  try {
    const url = new URL(value);
    return url.protocol === "https:" && !url.username && !url.password;
  } catch {
    return false;
  }
}

export function isIllustrativeUrl(value: string): boolean {
  try {
    return new URL(value).hostname === "example.test";
  } catch {
    return false;
  }
}
