// What the page says when the API refuses. The API is mocked here; the
// refusals themselves are tested in tests/budget and tests/routes.

import { expect, test, type Page, type Route } from "@playwright/test";
import type { ConsultState } from "../lib/types";

const API = "http://localhost:8000";
const USAGE_LIMIT = "The demo has reached its usage limit for now. Please try again later.";
const HOURLY_LIMIT = "Your hourly limit has been reached. Please try again later.";
const STILL_RUNNING =
  "This consultation is still running. You can undo the decision once processing has finished.";

const usageLimit = { code: "usage_limit", message: USAGE_LIMIT };

function consult(changes: Partial<ConsultState>): ConsultState {
  return {
    consult_id: "consult-1", status: "running", created_at: "2026-12-21T10:00:00Z",
    patient: {
      age: 79, sex: "female", weight_kg: 68, egfr: null, egfr_measured_at: null,
      conditions: [], events: [], labs: {},
    },
    regimen: [{
      id: "diazepam", substance: "diazepam", dose: 5, unit: "mg", frequency: "at night",
      route: "oral", started: "2024-01-01", prescriber_specialty: "psychiatry",
      indication_ref: null,
    }],
    specialties: ["psychiatry"], positions: {}, indication_mappings: [], findings: [],
    audit_log: [], proposals: [], ledger: [], coverage: {}, revision_count: 0, cost_ledger: [],
    cost_ceiling: 5, timing: [], awaiting_signoff: null, report: null,
    ...changes,
  };
}

const proposal = { id: "proposal-1", changes: [], created_at: "2026-12-21T10:00:00Z" };

function decided(status: "pending" | "approved"): ConsultState {
  return consult({
    status: status === "pending" ? "awaiting_signoff" : "running",
    proposals: [proposal],
    awaiting_signoff: {
      proposal_ref: proposal.id, requested_at: "2026-12-21T10:00:00Z", status, annotation: null,
    },
  });
}

function stream(state: ConsultState, end: { event: string; data: unknown }) {
  return (route: Route) => route.fulfill({
    contentType: "text/event-stream",
    body: [{ event: "snapshot", data: state }, end]
      .map((event, i) => `data: ${JSON.stringify({ seq: i + 1, node: null, ...event })}\n\n`)
      .join(""),
  });
}

const complete = { event: "complete", data: {} };

async function answer(page: Page, method: string, path: string, reply: (route: Route) => unknown) {
  await page.route(`${API}${path}`, (route) =>
    route.request().method() === method ? reply(route) : route.fallback(),
  );
}

for (const [name, status, body, message] of [
  ["usage limit", 503, { detail: usageLimit }, USAGE_LIMIT],
  ["hourly limit", 429, { detail: "too many requests from this address, try again later" }, HOURLY_LIMIT],
  ["ordinary error", 500, "", /could not start the consultation/],
] as const) {
  test(`starting a consultation: ${name}`, async ({ page }) => {
    await answer(page, "POST", "/consults", (route) => route.fulfill({ status, json: body }));
    await page.goto("/");
    await page.getByRole("button", { name: "run consultation" }).click();
    await expect(page.getByRole("alert").filter({ hasText: message })).toBeInViewport();
    await expect(page.getByRole("button", { name: "run consultation" })).toBeEnabled();
    await expect(page).toHaveURL("/");
  });
}

for (const [name, state, end, message, badge] of [
  ["usage limit", consult({ status: "failed" }), usageLimit, USAGE_LIMIT, "failed"],
  ["hourly limit on a repeat", consult({}), { code: "rate_limited", message: "x" }, HOURLY_LIMIT, "stopped"],
] as const) {
  test(`opening a consultation that cannot continue: ${name}`, async ({ page }) => {
    await answer(page, "GET", "/consults/consult-1/stream", stream(state, { event: "error", data: end }));
    await page.goto("/consult/consult-1");
    await expect(page.getByRole("alert").filter({ hasText: message })).toBeInViewport();
    await expect(page.getByText(badge, { exact: true })).toBeVisible();
    await expect(page.getByText("elapsed")).toHaveCount(0);
    await expect(page.getByText("arguing…")).toHaveCount(0);
  });
}

test("losing the connection does not leave the page looking busy", async ({ page }) => {
  let opened = 0;
  await answer(page, "GET", "/consults/consult-1/stream", (route) =>
    ++opened === 1 ? stream(consult({}), complete)(route) : route.abort(),
  );
  await page.goto("/consult/consult-1");
  await expect(page.getByRole("alert").filter({ hasText: "the connection was lost" })).toBeVisible();
  await expect(page.getByText("elapsed")).toHaveCount(0);
});

test("a refused approval keeps the decision open and can be made again", async ({ page }) => {
  let refuse = true;
  let state = decided("pending");
  await answer(page, "GET", "/consults/consult-1/stream", (route) => stream(state, complete)(route));
  await answer(page, "POST", "/consults/consult-1/approve", (route) => {
    if (refuse) return route.fulfill({ status: 503, json: { detail: usageLimit } });
    state = { ...decided("approved"), status: "completed", report: "the report" };
    return route.fulfill({ json: { consult_id: "consult-1" } });
  });
  await page.goto("/consult/consult-1");
  await page.getByPlaceholder("add a note for the record…").fill("keep this note");
  await page.getByRole("button", { name: "approve" }).click();
  await expect(page.getByRole("alert").filter({ hasText: USAGE_LIMIT }).last()).toBeInViewport();
  await expect(page.getByText("sign-off approved")).toHaveCount(0);
  await expect(page.getByPlaceholder("add a note for the record…")).toHaveValue("keep this note");

  refuse = false;
  await page.getByRole("button", { name: "approve" }).click();
  await expect(page.getByText("sign-off approved")).toBeVisible();
  await expect(page.getByText(USAGE_LIMIT)).toHaveCount(0);
});

test("an approval handed back undecided says why", async ({ page }) => {
  await answer(page, "GET", "/consults/consult-1/stream", stream(decided("pending"), complete));
  await answer(page, "POST", "/consults/consult-1/approve", (route) =>
    route.fulfill({ json: { consult_id: "consult-1" } }),
  );
  await page.goto("/consult/consult-1");
  await page.getByRole("button", { name: "approve" }).click();
  await expect(page.getByRole("alert").filter({ hasText: USAGE_LIMIT }).last()).toBeInViewport();
  await expect(page.getByRole("button", { name: "approve" })).toBeEnabled();
});

test("undo while the report is being written is explained", async ({ page }) => {
  let opened = 0;
  await answer(page, "GET", "/consults/consult-1/stream", (route) =>
    // The second stream stays open, as it does while a run is in progress.
    ++opened === 1 ? stream(decided("approved"), complete)(route) : undefined,
  );
  await answer(page, "POST", "/consults/consult-1/revert", (route) => route.fulfill({
    status: 409, json: { detail: { code: "still_running", message: "x" } },
  }));
  page.on("dialog", (dialog) => dialog.accept());
  await page.goto("/consult/consult-1");
  const undo = page.getByRole("button", { name: "undo and decide again" });
  await undo.click();
  await expect(page.getByRole("alert").filter({ hasText: STILL_RUNNING })).toBeInViewport();
  await expect(undo).toBeEnabled();
  await expect(page.getByText("sign-off approved")).toBeVisible();
  // Wider than the screen, and on a phone the message could be out of sight.
  expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)).toBe(0);
});
