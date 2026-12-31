import {test,expect} from "@playwright/test";

const widths=[320,360,375,390,412,430,768,1024,1366,1920,2560];
for (const [role,url] of [["citizen","citizen"],["gro","officer"],["admin","admin"],["field_officer","field"],["appellate_officer","appeals"],["supervisor","senior"]]){
 test(role+" landing page fits supported widths",async({page})=>{
  test.setTimeout(90000);
  await page.goto("/sign-in");
  await page.getByLabel("Email address").fill(role+".service.e2e@example.com");
  await page.getByLabel("Password",{exact:true}).fill("e2e-local-only-password");
  await page.getByRole("button",{name:"Sign in",exact:true}).click();
  await page.waitForURL("**/"+url);
  await expect(page.locator("h1").first()).toBeVisible();
  for(const width of widths){
   for(const height of [844,360]){
    await page.setViewportSize({width,height});
    await page.evaluate(()=>new Promise<void>(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>resolve()))));
    const issues=await page.evaluate(()=>{
      const main=document.querySelector("main");
      if(!main)return ["missing main"];
      return Array.from(main.querySelectorAll("button,a,input,select,h1")).filter(e=>{
        const rect=e.getBoundingClientRect();
        if(!rect.width||!rect.height||rect.right<=0||rect.left>=innerWidth)return false;
        for(let a=e.parentElement;a&&a!==main;a=a.parentElement){
          if(["auto","scroll"].includes(getComputedStyle(a).overflowX))return false;
        }
        return rect.right>innerWidth+1||rect.left< -1;
      }).map(e=>e.tagName+":"+(e.textContent||"").slice(0,30));
    });
    expect.soft(issues,role+" "+width+"x"+height).toEqual([]);
   }
  }
 });
}
