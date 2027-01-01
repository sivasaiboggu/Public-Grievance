import {expect,test} from "@playwright/test";
import {login} from "./login";

test("a photo can resolve ambiguity but cannot silently replace a clear report",async({page})=>{
  await login(page,"citizen","citizen");
  await page.goto("/citizen/report");
  await page.getByLabel("Short title").fill("Flooded crossing");
  const details=page.getByLabel("Detailed description");
  await details.fill("Standing water at the crossing outside the school.");
  await expect(page.getByText(/Predicted category · Waterlogging/)).toBeVisible();
  let previews=0;
  await page.route("**/api/v1/topics/photo",async route=>{
    previews++;
    await route.fulfill({json:{state:"match",code:"open_drain",model:"civic-scenes-1"}});
  });
  await page.locator(".early-photo summary").click();
  const raw=await page.evaluate(()=>{
    const c=document.createElement("canvas");
    c.width=400;c.height=400;
    const ctx=c.getContext("2d")!;
    ctx.fillStyle="white";ctx.fillRect(0,0,400,400);
    ctx.fillStyle="black";ctx.fillRect(50,50,150,180);
    return c.toDataURL().split(",")[1];
  });
  await page.locator(".early-photo input[type=file]").first().setInputFiles({
    name:"example.png",mimeType:"image/png",buffer:Buffer.from(raw,"base64")
  });
  await expect(page.getByText(/suggest different services/)).toBeVisible({timeout:15000});
  const next=page.getByRole("button",{name:"Next",exact:true});
  await next.click();
  await expect(details).toBeVisible();
  await details.fill("An open drain is visible beside the standing water.");
  await expect(page.getByText(/photo matches one/)).toBeVisible();
  await page.getByLabel("Short title").fill("Hazard near the school");
  await details.fill("An open drain is visible beside the school entrance.");
  await expect(page.getByText(/Text and photo agree/)).toBeVisible();
  await details.fill("There is a hazard near the front gate of the school.");
  await expect(page.getByText(/suggestion comes from the photo|photo suggests a service/)).toBeVisible();
  await details.fill("There is a pothole near the front gate of the school.");
  await expect(page.getByText(/suggest different services/)).toBeVisible();
  await page.getByRole("button",{name:/Use Road damage/}).click();
  await expect(page.getByText(/Report category · Road damage/)).toBeVisible();
  expect(previews).toBe(1);
  await next.click();
  await expect(page.getByText("Enter coordinates manually")).toBeVisible();
});
