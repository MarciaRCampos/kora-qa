import sys
sys.path.insert(0,__import__("os").path.dirname(__import__("os").path.abspath(__file__)))
from lib import *
from playwright.sync_api import sync_playwright
r=R()
with sync_playwright() as p:
    b=p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
    for ed in [__import__("lib").ED]:
        for (w,h) in SIZES:
            ctx,pg,fr=new_page(b,ed,w,h)
            pg.wait_for_timeout(600); pg.screenshot(path=f"{__import__('lib').CAP}/v_{ed}_{w}x{h}_0portao.png")
            fr.click("#abertura-go")
            for _ in range(30):
                pg.wait_for_timeout(300)
                if fr.evaluate("VideoPlayer.active()"): break
            pg.wait_for_timeout(2500); pg.screenshot(path=f"{__import__('lib').CAP}/v_{ed}_{w}x{h}_1video.png")
            fr.locator("body").press("Escape"); pg.wait_for_timeout(2500)
            pg.screenshot(path=f"{__import__('lib').CAP}/v_{ed}_{w}x{h}_2historia.png")
            r.check(fr.evaluate("document.documentElement.scrollWidth")<=w, f"{ed} {w}x{h}: abertura sem rolagem lateral")
            fr.locator("body").press("Escape"); pg.wait_for_timeout(1000); fr.locator("body").press("Enter"); pg.wait_for_timeout(1200)
            pg.screenshot(path=f"{__import__('lib').CAP}/v_{ed}_{w}x{h}_3menu.png")
            fr.click("#btn-start-new"); skip_cinema(fr,pg,"!VideoPlayer.active()&&!Cutscene.isActive()"); pg.wait_for_timeout(500)
            if fr.evaluate("Nav.visibleModals().length"): pg.screenshot(path=f"{__import__('lib').CAP}/v_{ed}_{w}x{h}_4base.png"); fr.locator("body").press("Escape"); pg.wait_for_timeout(400)
            pg.screenshot(path=f"{__import__('lib').CAP}/v_{ed}_{w}x{h}_5fase.png")
            r.check(fr.evaluate("document.documentElement.scrollWidth")<=w, f"{ed} {w}x{h}: tela da fase sem rolagem lateral")
            small=fr.evaluate("[...document.querySelectorAll('button')].filter(b=>b.offsetParent&&b.getBoundingClientRect().height>0&&b.getBoundingClientRect().height<28).map(b=>b.textContent.trim().slice(0,20))")
            if small: print("   botões baixos", ed, w,h, small[:6])
            errs=list(pg._errs); r.check(not errs, f"{ed} {w}x{h}: sem erro de console ({errs[:2]})")
            ctx.close()
    # reduzir movimento: sem vídeo, abertura segue
    ctx,pg,fr=new_page(b,__import__("lib").ED,reduce=True)
    fr.click("#abertura-go"); seen=False
    for _ in range(20):
        pg.wait_for_timeout(250)
        if fr.evaluate("VideoPlayer.active()"): seen=True
    r.check(not seen and fr.evaluate("Cutscene.isActive()||document.getElementById('abertura-gate').dataset.phase!=='power'"), "reduzir movimento: abertura sem vídeo e segue normalmente")
    ctx.close()
    # som no site: M desliga tudo durante a história
    ctx,pg,fr=new_page(b,__import__("lib").ED)
    fr.click("#abertura-go")
    for _ in range(40):
        pg.wait_for_timeout(300)
        if fr.evaluate("VideoPlayer.active()"): fr.locator("body").press("Escape")
        if fr.evaluate("Cutscene.isActive()&&GameAudio.voicePlaying()"): break
    r.check(fr.evaluate("GameAudio.voicePlaying()"), "voz gravada toca na abertura (no site)")
    fr.locator("body").press("m"); pg.wait_for_timeout(400)
    st=fr.evaluate("({f:GameAudio.flags(),v:GameAudio.voicePlaying(),i:document.getElementById('ab-sound').textContent})")
    r.check(not any(st['f'].values()) and not st['v'] and st['i']=='🔇', f"M desliga música, efeitos e voz ({st})")
    ctx.close(); b.close()
print(f"visual: {len(r.ok)} ok, {len(r.fail)} falhas")
for f in r.fail: print("  -",f)
