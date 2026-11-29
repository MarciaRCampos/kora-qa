import lib
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch()
    for ed,w,h,f in [t for t in [("gratis",390,844,0),("gratis",1366,768,76),("avancado",390,844,5)] if t[0]==lib.ED]:
        ctx,pg,fr=lib.new_page(b,ed,w,h)
        fr.click("#abertura-go"); pg.wait_for_timeout(800)
        for _ in range(6):
            fr.locator("body").press("Escape"); pg.wait_for_timeout(700)
            if fr.evaluate("document.getElementById('abertura-gate').dataset.phase")=="title": break
        fr.locator("body").press("Enter"); pg.wait_for_timeout(1200)
        fr.click("#btn-start-new"); pg.wait_for_timeout(800)
        lib.skip_cinema(fr,pg,"!VideoPlayer.active()&&!Cutscene.isActive()"); pg.wait_for_timeout(600)
        fr.evaluate(f"()=>{{Save.data && (Save.data.unlocked={f}+1); loadLevel({f},{{silent:true}});}}")
        lib.skip_cinema(fr,pg,"!VideoPlayer.active()&&!Cutscene.isActive()"); pg.wait_for_timeout(600)
        fr.evaluate("()=>{const b=document.getElementById('btn-toggle-hint'); b.scrollIntoView({block:'start'}); b.click(); }")
        pg.wait_for_timeout(500)
        pg.screenshot(path=f"{__import__('lib').CAP}/dica_{ed}_{w}.png")
        print(ed,w,f+1, fr.evaluate("document.getElementById('mission-hint').innerText")[:400].replace("\n"," / "))
        ctx.close()
    b.close()
