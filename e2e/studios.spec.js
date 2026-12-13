import {test,expect} from "@playwright/test";
for(const app of ["shotpilot","homeecho"]){
  test(app+" offline creation",async({page})=>{
    const errors=[];page.on("pageerror",e=>errors.push(e.message));
    await page.goto("/"+app);
    await page.screenshot({path:"test-results/"+app+"-home.png",fullPage:true});
    await expect(page.locator("#mode")).toContainText("MOCK");
    if(app==="shotpilot")await page.locator("[name=idea]").fill("闭馆后青铜鸟苏醒");
    else{
      await page.locator("[name=memory]").fill("海边放学的记忆");
      await page.locator("[name=recipient]").fill("妈妈");
      await page.locator("[name=message]").fill("记得海风");
      await page.locator("[name=sender]").fill("小明");
    }
    await page.locator("[name=duration]").selectOption("15");
    await page.locator("#create button").click();
    await expect(page.locator("#state")).toHaveText("AWAITING_APPROVAL");
    await expect(page.locator(".shot")).toHaveCount(4);
    await page.screenshot({path:"test-results/"+app+"-storyboard.png",fullPage:true});
    page.once("dialog",d=>d.accept());
    await page.locator("#generate").click();
    await expect(page.locator("#state")).toHaveText("COMPLETED",{timeout:90000});
    await expect(page.locator("#player")).toBeVisible();
    await expect(page.locator("#download")).toHaveAttribute("href",/film/);
    await expect.poll(()=>page.locator("#player").evaluate(v=>v.readyState)).toBeGreaterThan(0);
    await page.screenshot({path:"test-results/"+app+"-film.png",fullPage:true});
    if(app==="homeecho")await expect(page.locator("#message")).toHaveText("记得海风");
    else{
      await page.locator(".shot-select").nth(1).check();
      await page.locator("#note").fill("降低机位");
      await page.locator("#revise").click();
      await expect(page.locator("#state")).toHaveText("AWAITING_APPROVAL");
      await expect(page.locator("#versions")).toContainText("V2");
    }
    await page.screenshot({path:"test-results/"+app+".png",fullPage:true});
    await page.setViewportSize({width:390,height:844});
    await expect.poll(()=>page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(391);
    await page.screenshot({path:"test-results/"+app+"-mobile.png",fullPage:true});
    expect(errors).toEqual([]);
  });
}
