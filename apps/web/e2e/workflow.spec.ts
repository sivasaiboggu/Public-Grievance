import { test, expect } from "@playwright/test";

test("resident submission, officer verification and resident tracking", async ({
  browser,
}) => {
  const residentContext = await browser.newContext({
    geolocation: { latitude: 9.969, longitude: 76.26 },
    permissions: ["geolocation"],
    viewport: { width: 390, height: 844 },
  });
  const citizen = await residentContext.newPage();
  await citizen.goto("/");
  await citizen.getByRole("button", { name: "Lodge grievance" }).click();
  await citizen.getByText("New citizen? Create an account").click();
  await citizen.locator("#name").fill("E2E citizen");
  await citizen.locator("#email").fill(`citizen.${Date.now()}@example.com`);
  await citizen.locator("#password").fill("e2e-citizen-password-only");
  await citizen
    .getByRole("button", { name: "Create account", exact: true })
    .click();
  await citizen.locator('input[value="road_damage"]').check();
  const next = citizen.getByRole("button", { name: "Next", exact: true });
  await next.click();
  await citizen.locator("#title").fill("Pothole outside college gate");
  await citizen
    .locator("#description")
    .fill("A pothole and a garbage dump block the entrance to the college.");
  await next.click();
  await citizen
    .getByRole("button", { name: "Use my current location" })
    .click();
  await expect(citizen.getByText(/Pin placed/)).toBeVisible();
  await citizen.locator("#landmark-input").fill("College main gate");
  await next.click();
  await citizen.getByText("I can't take a photo safely").click();
  await citizen.locator("#safety-reason").fill("Fast traffic on the road.");
  await next.click();
  await citizen.getByText("Submit report", { exact: true }).click();
  await expect(citizen.locator(".receipt")).toBeVisible();
  const tracking = (
    await citizen.locator(".tracking-code").first().innerText()
  ).trim();
  expect(tracking).toMatch(/^GG-/);

  const officer = await browser.newPage({
    viewport: { width: 1440, height: 900 },
  });
  await officer.goto("/sign-in");
  await officer.locator("#email").fill("gro.e2e@example.com");
  await officer.locator("#password").fill("e2e-local-only-password");
  await officer.getByRole("button", { name: "Sign in", exact: true }).click();
  await officer.getByPlaceholder("Search reports").fill(tracking);
  await officer
    .getByRole("option")
    .filter({ hasText: tracking })
    .first()
    .click();
  await officer.locator(".issue-review select").nth(1).selectOption("pending");
  await officer
    .locator(".issue-review textarea")
    .fill("Both issues described. Inspection required.");
  await officer.getByRole("button", { name: "Save issue review" }).click();
  await expect(officer.getByText(/Issue review saved/)).toBeVisible();
  await officer
    .locator('select[id$="-status-select"]:visible')
    .first()
    .selectOption("under_review");
  const note = "Accepted for inspection by the municipal roads team.";
  await officer
    .locator('textarea[id$="-officer-note"]:visible')
    .first()
    .fill(note);
  await officer
    .getByText("Save update", { exact: true })
    .filter({ visible: true })
    .first()
    .click();
  await expect(officer.getByText(/The resident can see it/)).toBeVisible();
  await citizen.goto("/");
  await citizen.getByRole("button", { name: "Track status" }).click();
  await citizen.locator("dialog input").fill(tracking);
  await citizen.getByRole("button", { name: "Continue" }).click();
  await expect(citizen.getByText(note)).toBeVisible();
  await expect(citizen.locator(".issue-review")).toContainText(
    "Garbage dumping",
  );
  await officer.close();
  await residentContext.close();
});

for (const width of [360, 390, 430, 768, 1024, 1440, 1920]) {
  test(`portal fits ${width}px with reduced motion`, async ({ page }) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.setViewportSize({ width, height: 850 });
    await page.goto("/");
    await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
    await page.getByRole("button", { name: "Larger text" }).click();
    expect(
      await page.evaluate(() => document.body.scrollWidth <= innerWidth),
    ).toBe(true);
    await page.getByRole("button", { name: "Track status" }).click();
    await page.keyboard.press("Escape");
    await expect(page.locator("dialog")).not.toBeVisible();
  });
}
