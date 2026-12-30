import AxeBuilder from "@axe-core/playwright";
import { type Page, expect, test } from "@playwright/test";

const QUESTION = "What must a company tell its staff before it uses AI at work?";
const field = (page: Page) => page.getByLabel("Your question");
const follow = (page: Page) => page.getByLabel("Ask a follow-up");
const ask = (page: Page) => page.getByRole("button", { name: "Ask", exact: true });
const url = (offset: number) => `http://localhost:${Number(process.env.PORT ?? 3101) + offset}/`;
const chip = (page: Page, name: string) => page.getByRole("button", { name: new RegExp(`Source \\d+: ${name.replace(/[()]/g, "\\$&")}`) }).first();
const isPhone = (page: Page) => (page.viewportSize()?.width ?? 0) < 900;

async function home(page: Page, at = "/") {
  await page.goto(at);
  await expect(page.getByText(/left today/)).toBeVisible();
}
async function answered(page: Page, question = QUESTION) {
  await home(page);
  await field(page).fill(question);
  await ask(page).click();
  await expect(page.getByRole("button", { name: "Copy answer" })).toBeVisible();
}
async function openMenu(page: Page) {
  if (isPhone(page)) await page.getByRole("button", { name: "Open menu" }).click();
}

test("a question gets an answer with checked, numbered sources", async ({ page }) => {
  await answered(page);
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(QUESTION);
  await expect(page.locator(".answer")).toContainText("Deployers must use a high-risk system");
  await expect(page.getByRole("list", { name: "Sources" }).getByRole("button")).toHaveCount(2);
  await expect(page.getByRole("button", { name: /not exact/ })).toBeVisible();
  await expect(page.getByText("Not covered:")).toBeVisible();
  await expect(page.getByRole("heading", { name: "What decides your case" })).toBeVisible();
  await expect(page.getByText("Not legal advice.")).toHaveCount(1);
  await page.getByText("2 statements checked against the law text, 1 not exact").click();
  await expect(page.getByText("The quoted words are not in the cited passage.")).toBeVisible();
});

test("the question appears at once, with the steps and the first articles", async ({ page }) => {
  await home(page);
  const slow = "What slow duties does a company have?";
  await field(page).fill(slow);
  await ask(page).click();
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(slow);
  await expect(page.getByRole("list", { name: "Articles found so far" }).getByRole("listitem")).toHaveCount(4);
  await page.locator(".live summary").click();
  await expect(page.locator(".live li").first()).toContainText("Searched the Act");
  await page.getByRole("button", { name: "Stop", exact: true }).click();
});

test("a chip shows the quote and opens the full passage", async ({ page }) => {
  await answered(page);
  if (!isPhone(page)) {
    await chip(page, "Article 26(7)").hover();
    await expect(page.getByRole("tooltip").locator("mark")).toContainText("Before putting into service");
    await page.getByRole("button", { name: /not exact/ }).hover();
    await expect(page.getByRole("tooltip")).toContainText("The text speaks of employers");
  }
  await chip(page, "Article 26(7)").click();
  const panel = page.getByRole("complementary", { name: "Sources" });
  await expect(panel.locator("mark")).toContainText("Before putting into service");
  await expect(panel).toContainText("The text speaks of employers");
  await panel.getByRole("button", { name: "Previous source" }).click();
  await expect(panel.getByRole("heading", { name: "Article 26(1)" })).toBeVisible();
  await panel.getByRole("button", { name: "All sources" }).click();
  await expect(panel.getByRole("listitem")).toHaveCount(2);
  await page.keyboard.press("Escape");
  await expect(panel).toBeHidden();
  await expect(chip(page, "Article 26(7)")).toBeFocused();
});

test("a source opens at its paragraph, and the way back keeps the answer", async ({ page }) => {
  await answered(page);
  await chip(page, "Article 26(7)").click();
  await page.getByRole("link", { name: "Open in the Act" }).click();
  await expect(page).toHaveURL(/\/en\/art-26\/#art-26-7$/);
  await expect(page.locator("#art-26-7")).toBeInViewport();
  await expect(page.locator("#art-26-7")).toHaveClass(/target/);
  await page.getByRole("link", { name: "Back to the answer" }).click();
  await expect(page.locator(".answer")).toContainText("Deployers must use");
  await page.reload();
  await expect(page.locator(".answer")).toContainText("Deployers must use");
});

test("articles appear while typing, without a request to the server", async ({ page }) => {
  const calls: string[] = [];
  page.on("request", (r) => r.method() === "POST" && calls.push(r.url()));
  await home(page);
  await field(page).fill("Bußgeld bei verbotenen Praktiken");
  const rows = page.getByRole("region", { name: "Matching articles" });
  await expect(rows.getByRole("link").first()).toContainText("Artikel 100");
  await expect(page.getByRole("button", { name: "Deutsch" })).toHaveAttribute("aria-pressed", "true");
  await field(page).fill("zzzzqqq");
  await expect(page.getByText("No article contains these words. You can still ask.")).toBeVisible();
  expect(calls).toEqual([]);
});

test("a follow-up knows the last answer and stays in the thread", async ({ page }) => {
  await answered(page);
  let sent: { previous?: { question: string } } = {};
  page.on("request", (r) => {
    if (r.url().endsWith("/api/ask")) sent = r.postDataJSON();
  });
  await follow(page).fill("What is the price?");
  await follow(page).press("Enter");
  await expect(page.getByText("The Act does not answer this.")).toBeVisible();
  expect(sent.previous?.question).toBe(QUESTION);
  await expect(page.getByRole("list", { name: "Closest articles" })).toBeVisible();
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(QUESTION);
  await expect(page.locator(".turn")).toHaveCount(2);
});

test("suggested questions only fill the field", async ({ page }) => {
  await answered(page);
  await page.getByRole("button", { name: "Who does Article 26 apply to?" }).click();
  await expect(follow(page)).toHaveValue("Who does Article 26 apply to?");
  await expect(follow(page)).toBeFocused();
  await expect(page.locator(".turn")).toHaveCount(1);
});

test("copying gives the answer with citations and links", async ({ page }) => {
  await answered(page);
  await page.getByRole("button", { name: "Copy answer" }).click();
  await expect(page.getByText("Copied with citations")).toBeVisible();
  const text = await page.evaluate(() => navigator.clipboard.readText());
  expect(text).toContain('Article 26(1): "');
  expect(text).toContain("/en/art-26/#art-26-1");
  expect(text).toContain("Not legal advice.");
});

test("stopping keeps the question, and it can be continued after a reload", async ({ page }) => {
  await home(page);
  const slow = "What slow duties does a company have?";
  await field(page).fill(slow);
  await field(page).press("Enter");
  // The second step has begun, so the run has already been counted.
  await expect(page.getByText(/Opened more of the Act/).first()).toBeVisible({ timeout: 10_000 });
  await page.getByRole("button", { name: "Stop", exact: true }).click();
  await expect(page.getByText("Stopped.")).toBeVisible();
  await page.reload();
  await expect(page.getByText("This answer was interrupted.")).toBeVisible();
  const calls: string[] = [];
  page.on("request", (r) => r.method() === "POST" && calls.push(new URL(r.url()).pathname));
  await page.getByRole("button", { name: "Continue" }).click();
  await expect(page.getByRole("button", { name: "Stop", exact: true })).toBeVisible();
  expect(calls).toEqual(["/api/ask/next"]);
  await page.getByRole("button", { name: "Stop", exact: true }).click();
  await page.getByRole("button", { name: "Edit question" }).click();
  await expect(field(page)).toHaveValue(slow);
});

test("one failed step is tried again without bothering the visitor", async ({ page }) => {
  await answered(page, "What must a company do about broken rules?");
});

test("wrong input is explained at the field and costs nothing", async ({ page }) => {
  await home(page);
  await expect(ask(page)).toBeDisabled();
  await field(page).fill("???");
  await field(page).press("Enter");
  await expect(page.getByText("Write the question in words.")).toBeVisible();
  const long = "What about risk? ".repeat(80);
  await field(page).fill(long);
  await ask(page).click();
  await expect(page.getByText(/Shorten the question to 1,000 characters/)).toBeVisible();
  await expect(field(page)).toHaveValue(long);
});

test("a double click asks once, and Shift+Enter starts a new line", async ({ page }) => {
  const calls: string[] = [];
  page.on("request", (r) => r.url().endsWith("/api/ask") && calls.push(r.url()));
  await home(page);
  await field(page).fill("What about staff?");
  await field(page).press("Shift+Enter");
  await field(page).pressSequentially("And companies?");
  await expect(field(page)).toHaveValue("What about staff?\nAnd companies?");
  await ask(page).dblclick();
  await expect(page.getByRole("button", { name: "Copy answer" })).toBeVisible();
  expect(calls).toHaveLength(1);
});

test("recent questions can be opened, deleted and cleared", async ({ page }) => {
  await answered(page);
  await openMenu(page);
  await page.getByRole("navigation", { name: "Main" }).getByRole("link", { name: "New question" }).click();
  await expect(field(page)).toBeVisible();
  await openMenu(page);
  const recent = page.getByRole("region", { name: "Recent questions" });
  await recent.getByRole("link", { name: QUESTION }).click();
  await expect(page.locator(".answer")).toContainText("Deployers must use");
  await openMenu(page);
  await recent.getByRole("button", { name: `Delete: ${QUESTION}` }).click();
  await expect(recent.getByRole("link")).toHaveCount(0);
  await expect(field(page)).toBeAttached();
  expect(await page.evaluate(() => localStorage.getItem("aiact:threads"))).toBe("[]");
});

test("an answer keeps being written while the visitor reads the Act", async ({ page }) => {
  await home(page);
  await field(page).fill("What do companies owe their staff?");
  await field(page).press("Enter");
  await openMenu(page);
  await page.getByRole("link", { name: "Browse the Act" }).click();
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("The EU AI Act");
  await openMenu(page);
  await page.getByRole("link", { name: "What do companies owe their staff?" }).click();
  await expect(page.locator(".answer")).toContainText("Deployers must use");
});

test("an example opens at once, and a follow-up starts an own thread", async ({ page }) => {
  const calls: string[] = [];
  page.on("request", (r) => r.method() === "POST" && calls.push(r.url()));
  await home(page);
  await page.getByRole("region", { name: "Finished answers" }).getByRole("link").first().click();
  await expect(page.getByText(/Saved answer, written by AI/)).toBeVisible();
  expect(calls).toEqual([]);
  await follow(page).fill("What must staff know?");
  await follow(page).press("Enter");
  await expect(page).toHaveURL(/\?t=/);
  await expect(page.locator(".turn")).toHaveCount(2);
});

test("the reader has a tree, a search, dates and a question field", async ({ page }) => {
  await page.goto("/en/art-6/");
  await expect(page.getByText(/Applies from 2 December 2027/)).toBeVisible();
  if (isPhone(page)) await page.getByRole("button", { name: "Contents" }).click();
  const tree = page.getByRole("complementary", { name: "Contents" });
  await expect(tree.getByRole("link", { name: /Classification rules/ })).toHaveAttribute("aria-current", "page");
  if (!isPhone(page)) await page.keyboard.press("ControlOrMeta+k");
  await tree.getByRole("searchbox").fill("emotion workplace");
  await tree.getByRole("link", { name: /Article 5/ }).first().click();
  await expect(page).toHaveURL(/\/en\/art-5\/#/);
  await page.getByRole("link", { name: "Deutsch" }).click();
  await expect(page.getByRole("heading", { level: 1 })).toContainText("Artikel 5");
  await page.goto("/en/art-26/");
  await expect(page.getByText(/left today/)).toBeVisible();
  await page.getByLabel("Ask about Article 26").fill("Who is meant?");
  await page.getByLabel("Ask about Article 26").press("Enter");
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("Who is meant? (Article 26)");
});

test("theme and sidebar are remembered", async ({ page }) => {
  await home(page);
  await openMenu(page);
  await page.getByRole("button", { name: "Dark" }).click();
  await page.reload();
  expect(await page.evaluate(() => getComputedStyle(document.body).backgroundColor)).toBe("rgb(23, 24, 27)");
  if (isPhone(page)) return;
  await page.getByRole("button", { name: "Open or close the sidebar" }).click();
  await page.reload();
  await expect(page.getByRole("region", { name: "Recent questions" })).toBeHidden();
});

test("without live answers the rest still works", async ({ page }) => {
  await page.goto(url(3));
  await expect(page.getByText("Live answers are switched off right now.")).toBeVisible();
  await field(page).fill("Article 6");
  await expect(ask(page)).toBeDisabled();
  await expect(page.getByRole("region", { name: "Matching articles" }).getByRole("link").first()).toContainText("Article 6");
});

test("at the daily limit the page says so and stays useful", async ({ page }, info) => {
  test.skip(info.project.name !== "desktop", "One visitor, one question.");
  await page.goto(url(2));
  await expect(page.getByText("1 of 1 questions left today")).toBeVisible();
  await field(page).fill(QUESTION);
  await ask(page).click();
  await expect(page.getByRole("button", { name: "Copy answer" })).toBeVisible();
  await expect(page.getByText(/You have used today's free questions/)).toBeVisible();
  await page.getByRole("link", { name: "New question" }).first().click();
  await field(page).fill("And now?");
  await expect(ask(page)).toBeDisabled();
});

test("old addresses still work", async ({ page }) => {
  await page.goto("/evaluation/");
  await expect(page).toHaveURL(/how-it-works/);
  await page.goto("/?q=deepfake&lang=en");
  await expect(field(page)).toHaveValue("deepfake");
});

for (const scheme of ["light", "dark"] as const) {
  test(`no accessibility findings and no sideways scroll (${scheme})`, async ({ page }) => {
    test.slow();
    await page.emulateMedia({ colorScheme: scheme, reducedMotion: "reduce" });
    const check = async (name: string) => {
      const { violations } = await new AxeBuilder({ page }).analyze();
      expect(violations.map((v) => `${name}: ${v.id} ${v.nodes[0]?.target}`)).toEqual([]);
      const wide = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
      expect(wide, name).toBeLessThanOrEqual(0);
    };
    for (const path of ["/", "/examples/", "/examples/screening-applicants/", "/how-it-works/", "/answers/", "/privacy/", "/en/", "/en/art-26/#art-26-7", "/de/anx-III/", "/nothing/"]) {
      await page.goto(path);
      await check(path);
    }
    await answered(page);
    await check("answer");
    await chip(page, "Article 26(7)").click();
    await check("panel");
    await page.keyboard.press("Escape");
    await openMenu(page);
    await check("menu");
  });
}
