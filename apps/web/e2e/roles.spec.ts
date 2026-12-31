import {test,expect,type Page} from "@playwright/test";

async function login(page:Page,role:string,path:string){
 await page.goto("/sign-in");
 await page.getByLabel("Email address").fill(role+".service.e2e@example.com");
 await page.getByLabel("Password",{exact:true}).fill("e2e-local-only-password");
 await page.getByRole("button",{name:"Sign in",exact:true}).click();
 await page.waitForURL("**/"+path);
 await expect(page.locator("h1").first()).toBeVisible();
}
for (const width of [390,1366]){
 test.describe("Service journeys at "+width,()=>{
  test.use({viewport:{width,height:844}});
  test("admin updates the ward list",async({page})=>{
   await login(page,"admin","admin");
   await page.getByText("Settings",{exact:true}).first().click();
   const field=page.getByLabel("Ward names, one per line");
   await field.fill("Campus "+width);
   await page.getByRole("button",{name:"Save wards"}).click();
   await expect(page.getByText("Ward list saved")).toBeVisible();
   await page.reload();
   await page.getByText("Settings",{exact:true}).first().click();
   await expect(field).toHaveValue("Campus "+width);
  });
  test("supervisor downloads the performance report",async({page})=>{
   await login(page,"supervisor","senior");
   const file=page.waitForEvent("download");
   await page.getByText("Export CSV",{exact:true}).click();
   expect((await file).suggestedFilename()).toMatch(/\.csv$/);
  });
  test("field worker starts assigned work",async({page})=>{
   await login(page,"field_officer","field");
   await page.getByText("Field inspection "+width,{exact:true}).first().click();
   const started=page.waitForResponse(r=>r.url().endsWith("/progress")&&r.request().method()==="POST");
   await page.getByRole("button",{name:"Start job"}).first().click();
   expect((await started).ok()).toBeTruthy();
  });
  test("appellate officer hears a case and reopens it",async({page})=>{
   await login(page,"appellate_officer","appeals");
   const hearing=page.locator("article").filter({hasText:"Appeal review "+width});
   await hearing.locator("summary").click();
   await expect(hearing.getByText(/Checked at the site/)).toBeVisible();
   await hearing.locator("select").selectOption("accepted");
   await hearing.locator("textarea").fill("Return the report for another inspection.");
   await hearing.getByRole("button",{name:"Record decision"}).click();
   await expect(page.getByText(/Reopened for review/)).toBeVisible();
   await expect(hearing).toHaveCount(0);
  });
 });
}
