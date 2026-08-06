import type { Finding } from "@/lib/types";

const SEVERITY_ORDER = ["high", "moderate", "low", "undetermined"] as const;

function groupKey(finding: Finding): string {
  return finding.verdict === "undetermined" ? "undetermined" : (finding.severity ?? "moderate");
}

export function FindingsPanel({ findings }: { findings: Finding[] }) {
  if (findings.length === 0) {
    return (
      <p className="text-sm text-neutral-500 dark:text-neutral-400">
        no findings above threshold across the regimen
      </p>
    );
  }

  const groups = SEVERITY_ORDER.map((key) => ({
    key,
    items: findings.filter((f) => groupKey(f) === key),
  })).filter((g) => g.items.length > 0);

  return (
    <div className="flex flex-col gap-4">
      {groups.map((group) => (
        <div key={group.key}>
          <h3 className="mb-2 text-xs uppercase tracking-wide text-neutral-500 dark:text-neutral-400">
            {group.key} ({group.items.length})
          </h3>
          <ul className="flex flex-col gap-2">
            {group.items.map((finding) => (
              <li key={finding.rule_id} className="border-l-2 border-neutral-300 pl-2 text-sm dark:border-neutral-700">
                <p>{finding.human_message}</p>
                <p className="mt-0.5 text-xs text-neutral-500 dark:text-neutral-400">
                  {finding.source_citation}
                </p>
              </li>
            ))}
          </ul>
        </div>
      ))}
    </div>
  );
}
