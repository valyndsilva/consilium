import type { AdvocatePosition } from "@/lib/types";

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
        return (
          <div key={specialty} className="border border-neutral-200 p-3 dark:border-neutral-800">
            <div className="flex items-center gap-2">
              <span
                aria-hidden
                className="block h-2 w-2"
                style={{ backgroundColor: SPECIALTY_TINTS[specialty] ?? "#a3a3a3" }}
              />
              <span className="text-sm font-medium">{specialty}</span>
              {!position && (
                <span className="text-xs text-neutral-500 dark:text-neutral-400">
                  {stillRunning ? "arguing…" : "no position formed"}
                </span>
              )}
            </div>
            {position && (
              <div className="mt-2 flex flex-col gap-1 text-xs text-neutral-600 dark:text-neutral-400">
                <p>{position.rationale}</p>
                {position.objections.length > 0 && (
                  <ul className="list-inside list-disc">
                    {position.objections.map((o, i) => (
                      <li key={i}>{o}</li>
                    ))}
                  </ul>
                )}
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}
