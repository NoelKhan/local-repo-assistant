// Browser dashboard: polls /status and paints one tile per sensor and actuator.
const REFRESH_MS = 10_000;

interface Status {
  readings: Record<string, { value: number | null; stale: boolean }>;
  actuators: Record<string, boolean>;
}

export async function refresh(root: HTMLElement): Promise<void> {
  const res = await fetch("/status");
  const status: Status = await res.json();
  root.replaceChildren(
    ...Object.entries(status.readings).map(([name, r]) =>
      tile(name, r.stale ? "stale" : String(r.value)),
    ),
    ...Object.entries(status.actuators).map(([name, on]) => tile(name, on ? "on" : "off")),
  );
}

function tile(label: string, value: string): HTMLElement {
  const el = document.createElement("div");
  el.className = value === "stale" ? "tile tile--stale" : "tile";
  el.textContent = `${label}: ${value}`;
  return el;
}

export function start(root: HTMLElement): void {
  void refresh(root);
  setInterval(() => void refresh(root), REFRESH_MS);
}
