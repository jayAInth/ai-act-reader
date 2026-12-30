import { expect, test } from "@playwright/test";

// Article pages are made on the first visit, so a wrong setting shows up as "not found" for all of them.
test("article pages open, unknown addresses are not found", async ({ request }) => {
  for (const path of ["/en/art-6/", "/de/art-50/", "/en/anx-III/", "/en/rec-53/", "/en/", "/de/", "/examples/chatbot-disclosure/"])
    expect((await request.get(path)).status(), path).toBe(200);
  for (const path of ["/en/art-999/", "/fr/art-6/", "/fr/", "/nope/", "/examples/nope/"])
    expect((await request.get(path)).status(), path).toBe(404);
});
