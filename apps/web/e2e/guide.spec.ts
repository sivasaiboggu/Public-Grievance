import { test, expect } from "@playwright/test";
import { login } from "./login";
import { reply } from "../lib/guide";
import { roles } from "../lib/practice";

test("guide distinguishes service questions from case access", () => {
  for (const [q, phrase] of [
    ["How do I register a complaint?", "short title"],
    ["Who are you?", "Hello"],
    ["My street is flooded", "Waterlogging"],
    ["What about a water leak?", "Water supply"],
    ["When will my report be resolved?", "target hours"],
    ["How can I view my reports?", "timeline"],
    ["How do I upload a picture?", "JPEG"],
    ["Why is my category wrong?", "Change the Service field"],
    ["I want to report a pot hole", "Road damage"],
    ["Can I appeal a rejection?", "15 days"],
    ["What is the capital of France?", "clear answer"],
  ])
    expect(reply(q, "en").answer, q).toContain(phrase);
});

test("local guide retrieves answers, declines unknown topics and clears history", async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 640 });
  await page.goto("/");
  await page.getByRole("button", { name: "Ask Grid Guide" }).click();
  const dialog = page.getByRole("dialog");
  await dialog.getByRole("button", { name: "Appeal", exact: true }).click();
  await expect(dialog.getByText(/within 15 days/)).toBeVisible();
  const input = dialog.getByLabel("Ask about the portal");
  await input.fill("How can I track my complaint?");
  await input.press("Enter");
  await expect(dialog.getByRole("link", { name: /Track status/ })).toBeVisible();
  await input.fill("water leakage");
  await input.press("Enter");
  await expect(dialog.getByText(/Possible service: Water supply/)).toBeVisible();
  await input.fill("Calculate tomorrow's cricket score");
  await input.press("Enter");
  await expect(dialog.getByText(/clear answer/)).toBeVisible();
  await dialog.getByLabel("Clear conversation").click();
  await expect(dialog.getByRole("link")).toHaveCount(0);
  await page.keyboard.press("Escape");
  await expect(dialog).toBeHidden();
});

test("contact details can be masked without a prediction panel", async ({ page }) => {
  await login(page, "citizen", "citizen");
  await page.goto("/citizen/report");
  await page
    .getByLabel("Detailed description")
    .fill("Pothole beside the library. Call 9876543210 or demo@example.com");
  await page.getByText("Mask contact details").click();
  await expect(page.getByLabel("Detailed description")).toHaveValue(
    "Pothole beside the library. Call [removed] or [removed]",
  );
  await page.getByLabel("Short title").fill("Pothole beside the library");
  await expect(page.getByLabel("Short title")).toHaveValue("Pothole beside the library");
  await expect(page.getByLabel("Service", { exact: true })).toHaveValue("road_damage");
  const next = page.getByRole("button", { name: "Next", exact: true });
  await next.click();
  await page.getByText("Enter coordinates manually").click();
  await page.getByLabel("Latitude", { exact: true }).fill("9.98");
  await page.getByLabel("Longitude", { exact: true }).fill("76.28");
  await page.getByText("Apply coordinates").click();
  await page.locator("#landmark-input").fill("College library");
  await next.click();
  const png = await page.evaluate(() => {
    const canvas = document.createElement("canvas");
    canvas.width = 160;
    canvas.height = 140;
    canvas.getContext("2d")!.fillRect(0, 0, 160, 140);
    return canvas.toDataURL().split(",")[1];
  });
  await page
    .locator("input[type=file]")
    .first()
    .setInputFiles({ name: "dark.png", mimeType: "image/png", buffer: Buffer.from(png, "base64") });
  await expect(page.getByText(/Very dark/)).toBeVisible({ timeout: 15000 });
  await next.click();
  await page.getByRole("button", { name: "Back", exact: true }).click();
  await expect(page.getByAltText("Selected preview")).toBeVisible();
});

for (const role of roles)
  test("isolated staff exercise " + role.id, async ({ page }) => {
    test.skip(process.env.NEXT_PUBLIC_DISPOSABLE_DEMO !== "1");
    await page.goto("/sign-in");
    await page.getByText("Sample sign-in details").click();
    await page.getByText(role.email, { exact: true }).click();
    await page.getByRole("button", { name: "Sign in", exact: true }).click();
    await expect(page.getByRole("heading", { name: role.name, exact: true })).toBeVisible();
    await expect(page.getByText("Save practice decision")).toHaveCount(0);
    const button = (name: string) => page.getByRole("button", { name, exact: true });
    if (role.id === "officer") {
      await page.getByLabel("Decision reason").fill("Inspect the crossing");
      await button("Assign to Drainage").click();
      await button("Field officer").click();
      await page.getByText("Market Lane", { exact: true }).click();
      await button("Start site visit").click();
      await page.getByLabel("Work completed on site").fill("Secured the missing cover");
      await button("Send work for review").click();
      await button("Grievance officer").click();
      await page.getByText("Missing drain cover", { exact: true }).first().click();
      await expect(page.getByText("Secured the missing cover", { exact: true })).toBeVisible();
      await page.getByLabel("Decision reason").fill("Work independently checked");
      await button("Approve and close").click();
      await expect(page.getByRole("status").filter({ hasText: "Approve and close" })).toBeVisible();
    } else if (role.id === "field") {
      await button("Start site visit").click();
      await expect(button("Send work for review")).toBeDisabled();
      await expect(button("Approve and close")).toHaveCount(0);
    } else if (role.id === "senior") {
      await button("Past target only").click();
      await page.getByLabel("Follow-up instruction").fill("Please arrange inspection");
      await button("Record follow-up").click();
      await expect(page.getByText(/Supervisor follow-up/)).toBeVisible();
    } else if (role.id === "appeals") {
      await page.getByLabel("Written appeal decision").fill("Review the new photographs");
      await button("Reopen for review").click();
      await expect(page.getByText(/No matching cases/)).toBeVisible();
      await button("Grievance officer").click();
      await expect(page.getByText("Flooded underpass", { exact: true }).first()).toBeVisible();
    } else {
      await page.getByLabel("Default team").first().selectOption("Stormwater");
      await button("Save service").first().click();
      await page.reload();
      await button("Grievance officer").click();
      await expect(page.getByLabel("Assign to team")).toHaveValue("Stormwater");
    }
    await page.setViewportSize({ width: 320, height: 700 });
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(320);
    expect(await page.evaluate(() => sessionStorage.getItem("gg_auth"))).toBeNull();
    await button("Sign out").click();
    await expect(page).toHaveURL(/sign-in$/);
    expect(await page.evaluate(() => sessionStorage.getItem("gg-exercise-2"))).toBeNull();
  });

test("GPS places one pin and a late update cannot undo a manual position", async ({ page, context }) => {
  await context.grantPermissions(["geolocation"]);
  await context.setGeolocation({ latitude: 9.969, longitude: 76.285, accuracy: 16 });
  await login(page, "citizen", "citizen");
  await page.goto("/citizen/report");
  await page.getByLabel("Short title").fill("Road damage");
  await page.getByLabel("Detailed description").fill("Deep pothole outside the library gate.");
  await expect(page.getByLabel("Service", { exact: true })).toHaveValue("road_damage");
  await page.getByRole("button", { name: "Next", exact: true }).click();
  await expect(page.getByText(/9.96900, 76.28500/)).toBeVisible();
  await expect(page.locator(".leaflet-marker-icon")).toHaveCount(1);
  await page.evaluate(() => {
    navigator.geolocation.getCurrentPosition = (resolve) => {
      window.addEventListener(
        "delayed-location",
        () => resolve({ coords: { latitude: 10, longitude: 77, accuracy: 2 } } as GeolocationPosition),
        { once: true },
      );
    };
  });
  await page.getByRole("button", { name: "Use my current location" }).click();
  await page.getByText("Enter coordinates manually").click();
  await page.getByLabel("Latitude", { exact: true }).fill("0");
  await page.getByLabel("Longitude", { exact: true }).fill("-1");
  await page.getByText("Apply coordinates").click();
  await page.evaluate(() => window.dispatchEvent(new Event("delayed-location")));
  await expect(page.getByText(/0.00000, -1.00000/)).toBeVisible();
  await expect(page.locator(".leaflet-marker-icon")).toHaveCount(1);
});
