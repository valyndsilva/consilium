import type { AdvocatePosition } from "@/lib/types";
import { CARD } from "@/lib/ui";

const SPECIALTY_TINTS: Record<string, string> = {
  cardiology: "#8fb3c9", endocrinology: "#b3a17e", psychiatry: "#a98fc9",
  rheumatology: "#8fc9a1", neurology: "#c98f9d", urology: "#c9b28f",
  gastroenterology: "#8fc9c0", "pain-management": "#c98fae",
};

// Advocates run once, early in the graph. Once the run has moved past that
// point (anything beyond "running"), a missing position is not still in
// progress, it degraded (timeout or a downstream failure like a rate
// limit) and never will resolve. Showing "arguing…" forever would be wrong.
const ADVOCATES_STILL_RUNNING: string[] = ["created", "running"];

export function SpecialtyPanel({
  specialties,
  positions,
  status,
}: {
  specialties: string[];
  positions: Record<string, AdvocatePosition>;
  status: string;
}) {
  const stillRunning = ADVOCATES_STILL_RUNNING.includes(status);

  return (
    <div className="flex flex-col gap-3">
      {specialties.map((specialty) => {
        const position = positions[specialty];
        const tint = SPECIALTY_TINTS[specialty] ?? "#a3a3a3";
        return (
          <div key={specialty} className={`${CARD} p-4`}>
            <div className="flex items-center gap-2.5">
              <span
                aria-hidden
                className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full text-[10px] font-semibold uppercase text-white"
                style={{ backgroundColor: tint }}
              >
                {specialty.slice(0, 2)}
              </span>
              <span className="text-sm font-medium">{specialty}</span>
            </div>
            {position ? (
              <div className="mt-3 flex flex-col gap-1.5 text-xs leading-relaxed text-neutral-600 dark:text-neutral-400">
                <p>{position.rationale}</p>
                {position.objections.length > 0 && (
                  <ul className="list-inside list-disc space-y-0.5">
                    {position.objections.map((o, i) => (
                      <li key={i}>{o}</li>
                    ))}
                  </ul>
                )}
              </div>
            ) : (
              <p className="mt-3 border-t border-dashed border-neutral-200 pt-2.5 text-xs text-neutral-400 dark:border-neutral-700 dark:text-neutral-600">
                {stillRunning ? "arguing…" : "didn't weigh in"}
              </p>
            )}
          </div>
        );
      })}
    </div>
  );
}
