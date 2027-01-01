import { expect, test } from "@playwright/test";

test("service directory supports six languages at phone width", async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 720 });
  await page.goto("/");
  const search = page.getByRole("searchbox");
  await expect(page.locator('a[href*="#service="]').first()).toBeVisible();
  for (const code of ["hi","te","ta","kn","ml","en"]) {
    await page.locator("button[lang="+code+"]").click();
    await expect(page.locator("button[lang="+code+"]")).toHaveAttribute("aria-pressed","true");
    await expect(search).toBeVisible();
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(320);
  }
  await search.fill("xyznotaservice");
  await expect(page.getByText("No matching services")).toBeVisible();
  await search.clear();
  const service = page.locator('a[href*="#service="]').first();
  await service.click();
  await expect(page).toHaveURL(/sign-in#service=/);
});

test("editing the ID clears a pending public lookup", async ({page})=>{
  await page.goto("/track");
  const input=page.getByLabel("Tracking ID");
  await input.fill("GG-TEST-OLD");
  let release!: () => void;
  const gate=new Promise<void>(resolve=>{release=resolve});
  await page.route("**/public/track/GG-TEST-OLD",async route=>{
    await gate;
    await route.fulfill({status:404});
  });
  const started=page.waitForRequest("**/public/track/GG-TEST-OLD");
  await page.getByRole("button",{name:"Check status"}).click();
  await started;
  await input.fill("GG-TEST-NEW");
  release();
  await expect(page.locator("main.public-sheet form + section[aria-live]")).toBeEmpty();
});

test("tracking keeps language and translates server errors", async ({page})=>{
  await page.goto("/track");
  await page.getByRole("combobox").selectOption("te");
  await page.reload();
  await expect(page.locator("main.public-sheet")).toHaveAttribute("lang","te");
  await page.route("**/public/track/GG-TEST-LANG", route=>route.fulfill({status:404}));
  await page.getByLabel("ట్రాకింగ్ ఐడీ").fill("GG-TEST-LANG");
  await page.getByRole("button",{name:"స్థితి చూడండి"}).click();
  await expect(page.getByText("కనిపించలేదు. పూర్తి ఐడీని తనిఖీ చేయండి.")).toBeVisible();
  await page.getByRole("combobox").selectOption("en");
  await expect(page.getByText("No match. Check the full tracking ID.")).toBeVisible();
});

test("civic illustration respects motion settings and directory navigation", async ({page})=>{
  await page.emulateMedia({reducedMotion:"reduce"});
  await page.goto("/");
  await expect(page.getByRole("searchbox")).toBeVisible();
  for(const width of [320,390,768,1024,1440,2560]){
    await page.setViewportSize({width,height:820});
    expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
  }
  await expect(page.locator("main svg[viewBox='0 0 510 278']")).toBeVisible();
  expect(await page.locator("main svg[viewBox='0 0 510 278']").evaluate(el=>el.getAnimations({subtree:true}).length)).toBe(0);
  await page.getByRole("link",{name:"Skip to services"}).click();
  await expect(page.locator("#services")).toBeFocused();
  await expect(page.getByRole("searchbox")).toBeInViewport();
});

test("local credentials stay separate from public demo sessions", async ({page})=>{
  await page.goto("/sign-in");
  await expect(page.getByLabel("Email address")).toBeVisible();
  const demo = page.getByRole("button", {name:"Try citizen demo"});
  if (process.env.NEXT_PUBLIC_DISPOSABLE_DEMO !== "1") {
    await expect(demo).toHaveCount(0);
    return;
  }
  await page.getByLabel("Email address").fill("citizen@grievancegrid.test");
  await page.getByRole("button",{name:"Sign in",exact:true}).click();
  await expect(page.getByRole("alert")).toContainText("only in the local demo");
  await demo.click();
  await expect(page).toHaveURL(/\/citizen$/);
});
