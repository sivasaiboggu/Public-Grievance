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
