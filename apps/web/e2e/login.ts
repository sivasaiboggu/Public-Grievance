import {expect, type Page} from "@playwright/test";

export async function login(page:Page,role:string,path:string){
 await page.goto("/sign-in");
 await page.getByLabel("Email address").fill(role+".service.e2e@example.com");
 await page.getByLabel("Password",{exact:true}).fill("e2e-local-only-password");
 await page.getByRole("button",{name:"Sign in",exact:true}).click();
 await page.waitForURL("**/"+path);
 await expect(page.locator("h1").first()).toBeVisible();
}
