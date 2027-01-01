import { test, expect } from "@playwright/test";
import { randomUUID } from "node:crypto";
const base = "http://127.0.0.1:3000";
test.beforeEach(async ({ page, request }) => {
  const tenant = process.env.TEST_TENANT!,
    password = process.env.TEST_PASSWORD!;
  if (!tenant || !password)
    throw Error("Run python -m backend.browser_tests from repository root");
  expect(
    (
      await request.post(base + "/api/auth/login", {
        data: { tenant, username: "tester", password },
      })
    ).ok(),
  ).toBeTruthy();
  await page.goto(base);
  await page.getByLabel("Workspace", { exact: true }).fill(tenant);
  await page.getByLabel("Username", { exact: true }).fill("tester");
  await page.getByLabel("Password", { exact: true }).fill(password);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByText("Sign out")).toBeAttached();
});
test("upload, verify, flag, revisit and retire a synthetic runbook", async ({
  page,
  request,
}) => {
  test.setTimeout(120000);
  const name = "orchid-" + randomUUID() + ".md";
  const question = "Why is the Orchid turbine sensor blinking violet?";
  const inventory = async () =>
    (await (await request.get(base + "/api/documents")).json()).documents.find(
      (d: { source: string }) => d.source === name,
    );
  const config = await (await request.get(base + "/api/documents")).json();
  test.skip(!config.model.startsWith("BAAI"), "Local provider only");
  let thread: string | null = null;
  page.on("dialog", (dialog) => dialog.accept());
  try {
    await page.goto(base + "/library");
    await expect(
      page.getByRole("button", { name: "Upload document" }),
    ).toBeEnabled();
    await page.locator("input[type=file]").setInputFiles({
      name,
      mimeType: "text/markdown",
      buffer: Buffer.from(
        "# " +
          question +
          "\n## Diagnosis\nA blinking violet Orchid turbine sensor requires checking the amber relay counter.",
      ),
    });
    await expect(page.getByText(name + " · indexed · revision 1")).toBeVisible({
      timeout: 60000,
    });
    await page.getByRole("button", { name: "New conversation" }).click();
    await page.getByLabel("Question", { exact: true }).fill(question);
    await page.getByLabel("Send question").click();
    await expect(page.locator("summary").filter({ hasText: name })).toBeVisible(
      { timeout: 30000 },
    );
    thread = new URL(page.url()).searchParams.get("thread");
    expect(thread).toBeTruthy();
    await page.locator("summary").filter({ hasText: name }).click();
    const href = await page
      .getByText("Open source")
      .first()
      .getAttribute("href");
    const source = await request.get(base + href);
    expect(await source.text()).toContain("amber relay counter");
    await page.getByText("Flag incorrect").click();
    await expect(page.getByText("Flagged")).toBeVisible();
    await page.reload();
    await expect(page.getByText("Flagged")).toBeVisible();
    await page.getByText("Knowledge base", { exact: false }).first().click();
    await page.getByLabel("Filter documents").fill(name);
    await page.getByLabel("Reindex " + name).click();
    await expect(page.getByText(name + " reindexed.")).toBeVisible();
    expect((await inventory()).revision).toBe(2);
    expect((await request.get(base + href)).status()).toBe(404);
    await page.getByLabel("Delete " + name).click();
    await expect(page.getByText(name + " removed from search.")).toBeVisible();
    expect(await inventory()).toBeUndefined();
    await page.goto(base + "/?thread=" + thread);
    await expect(page.getByText(/Source access was revoked/)).toBeVisible();
    await expect(page.getByText("Open source")).toHaveCount(0);
  } finally {
    const doc = await inventory();
    if (doc)
      await request.delete(
        base + "/api/documents/" + doc.id + "?revision=" + doc.revision,
      );
    if (thread) await request.delete(base + "/api/conversations/" + thread);
  }
});
test("mobile navigation and an invalid upload", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 790 });
  await page.goto(base);
  await page.getByLabel("Open navigation").click();
  await page.getByRole("link", { name: /Knowledge base/ }).click();
  await expect(
    page.getByRole("button", { name: "Upload document" }),
  ).toBeEnabled();
  await page.locator("input[type=file]").setInputFiles({
    name: "empty.txt",
    mimeType: "text/plain",
    buffer: Buffer.from(" "),
  });
  await expect(page.getByRole("status")).toContainText("readable text");
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(
    375,
  );
});
test("ticket search and editable escalation keep historical and current fixes separate", async ({
  page,
}) => {
  await page.goto(base);
  await page.getByRole("link", { name: "Ticket investigation" }).click();
  await page.getByText(/Try a database example/).click();
  await page.getByText("Find similar tickets").click();
  const match = page.locator("summary").first();
  await expect(match).toContainText("Connection pool exhaustion");
  await match.click();
  await expect(page.getByText("Previous fix").first()).toBeVisible();
  await page
    .getByLabel("Attempted fixes")
    .fill("Reduced concurrency in the test client");
  await page.getByText("Draft escalation").click();
  const draft = page.getByLabel("Escalation draft");
  await expect(draft).toHaveValue(/Reduced concurrency in the test client/);
  await expect(draft).toHaveValue(/SYN-/);
  await draft.fill("Reviewed draft");
  await expect(draft).toHaveValue("Reviewed draft");
});
test("administrator registers a viewer and signs out", async ({ page }) => {
  await page.getByRole("button", { name: "Members", exact: true }).click();
  const dialog = page.getByRole("dialog");
  const username = "viewer" + randomUUID().slice(0, 8);
  await dialog.getByLabel("Username").fill(username);
  await dialog.getByLabel("Password").fill(randomUUID());
  await dialog.getByRole("button", { name: "Add member" }).click();
  await expect(dialog.getByLabel("Role for " + username)).toHaveValue("viewer");
  await dialog.getByRole("button", { name: "Close" }).click();
  await page.getByRole("button", { name: "Sign out" }).click();
  await expect(page.getByRole("button", { name: "Sign in" })).toBeVisible();
});
test("trace an unsupported approval request without disclosing the question", async ({
  page,
}) => {
  const res = await page.request.post(base + "/api/ask", {
    data: { question: "Who approves the violet Orchid release?" },
  });
  expect(res.ok()).toBeTruthy();
  await page.getByRole("link", { name: "Operations" }).click();
  await expect(page.getByText("API and database ready")).toBeVisible();
  await page.getByLabel("Request ID").fill(res.headers()["x-request-id"]);
  await page.getByRole("button", { name: "Inspect", exact: true }).click();
  await expect(page.getByText(/HTTP 200.*missing_authority/)).toBeVisible();
  await expect(page.getByText(/violet Orchid release/)).toHaveCount(0);
  await expect(
    page.getByText(/Consult the approved policy owner/),
  ).toBeVisible();
});
