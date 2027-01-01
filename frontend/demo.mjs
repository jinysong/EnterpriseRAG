/** Record a synthetic workspace after authentication, never the login form. */
import { chromium } from "@playwright/test";
import { mkdtemp } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { readFile } from "node:fs/promises";
const browser = await chromium.launch();
const dir = await mkdtemp(join(tmpdir(), "rag-demo-"));
try {
  const context = await browser.newContext({
    baseURL: "http://127.0.0.1:3000",
    viewport: { width: 1280, height: 900 },
    recordVideo: { dir, size: { width: 1280, height: 900 } },
  });
  const send = async (path, data) => {
    const r = await context.request.post("/api/" + path, { data });
    if (!r.ok()) throw Error(path + " " + r.status());
    return r.json();
  };
  await send("auth/login", {
    tenant: process.env.TEST_TENANT,
    username: "tester",
    password: process.env.TEST_PASSWORD,
  });
  if (
    !(
      await (await context.request.get("/api/documents")).json()
    ).model.startsWith("BAAI")
  )
    throw Error("Use local mode");
  for (const source of ["docker-restarts.md", "k8s-service.md"]) {
    await send("documents", {
      source,
      markdown: await readFile("../data/articles/" + source, "utf8"),
    });
  }
  const page = await context.newPage();
  const pause = (ms) => page.waitForTimeout(ms);
  await page.goto("/");
  async function ask(question) {
    const input = page.getByLabel("Question", { exact: true });
    await input.pressSequentially(question, { delay: 42 });
    const answer = page.waitForResponse((r) => r.url().endsWith("/api/chat"));
    await page.getByLabel("Send question").click();
    const body = await (await answer).json();
    await pause(2200);
    return body;
  }
  const first = await ask(
    "Why is my Docker container restarting continuously?",
  );
  if (!first.sources.length) throw Error("Missing Docker evidence");
  await page.locator("summary").first().click();
  await pause(2800);
  await page.getByRole("button", { name: "New conversation" }).click();
  const second = await ask(
    "Which manager can approve a Kubernetes production deployment?",
  );
  if (second.reason !== "missing_authority")
    throw Error("Unexpected authority decision");
  await page.getByRole("link", { name: "Operations" }).click();
  await page.getByLabel("Request ID").fill(second.request_id);
  await page.getByRole("button", { name: "Inspect", exact: true }).click();
  await page.getByText(/Consult the approved policy owner/).waitFor();
  await pause(3500);
  await page
    .getByRole("button", { name: /chat.*extractive/ })
    .first()
    .click();
  await page.getByText(/HTTP 200.*extractive/).waitFor();
  await pause(3600);
  await context.close();
  await page.video().saveAs("../docs/demo.webm");
  await page.video().delete();
} finally {
  await browser.close();
}
