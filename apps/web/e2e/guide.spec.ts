import {test,expect} from "@playwright/test";
import {login} from "./login";
import {roles} from "../lib/practice";

test("local guide retrieves answers, declines unknown topics and clears history",async({page})=>{
  await page.setViewportSize({width:320,height:640});
  await page.goto("/");
  await page.getByRole("button",{name:"Ask Grid Guide"}).click();
  const dialog=page.getByRole("dialog");
  await dialog.getByRole("button",{name:"Appeal",exact:true}).click();
  await expect(dialog.getByText(/within 15 days/)).toBeVisible();
  const input=dialog.getByLabel("Ask about the portal");
  await input.fill("How can I track my complaint?");
  await input.press("Enter");
  await expect(dialog.getByRole("link",{name:/Track status/})).toBeVisible();
  await input.fill("Calculate tomorrow's cricket score");
  await input.press("Enter");
  await expect(dialog.getByText(/clear answer/)).toBeVisible();
  await dialog.getByLabel("Clear conversation").click();
  await expect(dialog.getByRole("link")).toHaveCount(0);
  await page.keyboard.press("Escape");
  await expect(dialog).toBeHidden();
});

test("contact details can be masked and a title suggested",async({page})=>{
  await login(page,"citizen","citizen");
  await page.goto("/citizen/report");
  await page.getByLabel("Detailed description").fill("Pothole beside the library. Call 9876543210 or demo@example.com");
  await page.getByText("Mask contact details").click();
  await expect(page.getByLabel("Detailed description")).toHaveValue("Pothole beside the library. Call [removed] or [removed]");
  await page.getByText("Use opening words as title").click();
  await expect(page.getByLabel("Short title")).toHaveValue("Pothole beside the library");
  await expect(page.getByText(/Predicted category · Road damage/)).toBeVisible();
});

for(const role of roles)test("isolated staff exercise "+role.id,async({page})=>{
  test.skip(process.env.NEXT_PUBLIC_DISPOSABLE_DEMO!=="1");
  await page.goto("/sign-in");
  await page.getByText("Sample sign-in details").click();
  await page.getByText(role.email,{exact:true}).click();
  await page.getByRole("button",{name:"Sign in",exact:true}).click();
  await expect(page.getByRole("heading",{name:role.name,exact:true})).toBeVisible();
  await page.getByLabel("Next action").selectOption({index:1});
  await page.getByLabel("Reason or work note").fill("Example site visit");
  await page.getByText("Save practice decision").click();
  await expect(page.getByText("Practice decision saved")).toBeVisible();
  expect(await page.evaluate(()=>sessionStorage.getItem("gg_auth"))).toBeNull();
  await page.getByRole("button",{name:"Sign out"}).click();
  await expect(page).toHaveURL(/sign-in$/);
});
