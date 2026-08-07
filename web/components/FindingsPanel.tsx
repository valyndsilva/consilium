import type { Finding } from "@/lib/types";
import { BADGE_BASE, CARD, SEVERITY_BADGE, type Severity } from "@/lib/ui";

const SEVERITY_ORDER = ["high", "moderate", "low", "undetermined"] as const;

function groupKey(finding: Finding): Severity {
  return finding.verdict === "undetermined" ? "undetermined" : (finding.severity ?? "moderate");
}

export function FindingsPanel({ findings }: { findings: Finding[] }) {
  if (findings.length === 0) {
    return (
      <p className={`${CARD} px-4 py-6 text-center text-sm text-neutral-500 dark:text-neutral-400`}>
        no findings above threshold across the regimen
      </p>
    );
  }

  const groups = SEVERITY_ORDER.map((key) => ({
    key,
    items: findings.filter((f) => groupKey(f) === key),
  })).filter((g) => g.items.length > 0);

  return (
    <div className="flex flex-col gap-5">
      {groups.map((group) => (
        <div key={group.key}>
          <div className="mb-2 flex items-center gap-2">
            <span className={`${BADGE_BASE} ${SEVERITY_BADGE[group.key]}`}>{group.key}</span>
            <span className="text-xs text-neutral-500 dark:text-neutral-400">{group.items.length}</span>
          </div>
          <ul className="flex flex-col gap-2">
            {group.items.map((finding) => (
              <li
                key={`${finding.rule_id}:${finding.affected_drugs.join(",")}`}
                className={`${CARD} p-3 text-sm`}
              >
                <p>{finding.human_message}</p>
                <p className="mt-1 text-xs text-neutral-500 dark:text-neutral-400">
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
