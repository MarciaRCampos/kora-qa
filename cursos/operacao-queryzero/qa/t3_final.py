import sys
sys.path.insert(0,__import__("os").path.dirname(__import__("os").path.abspath(__file__)))
from lib import *
from playwright.sync_api import sync_playwright
ed=sys.argv[1]; r=R()
SETUP="""(n=>{for(let i=0;i<n-1;i++){completedLevels.add(i);Save.markCompleted(LEVELS[i].id);}
 Save.get().treasures=[TREASURES[0].id,TREASURES[1].id]; Save.get().points=8450;
 Save.get().chapterMedals=Array.from({length:Math.ceil(n/5)-1},(_,i)=>i);
 if(EDICAO.id==='avancado'){const s=Save.get().projects;const p=PROJECTS[0];s.solutions[p.id]={};p.tasks.forEach((t,i)=>s.solutions[p.id][i]=t.expectedQuery);s.repos[p.id]='https://github.com/anabeatriz/'+p.id;}
 Save.persist(); restoreProgress(); hideStartScreen(); gameStarted=true; loadLevel(n-1,{silent:true});})(LEVELS.length)"""
NONBLANK="""(id=>{const c=document.getElementById(id);if(!c)return 0;const d=c.getContext('2d').getImageData(0,0,c.width,c.height).data;const s=new Set();for(let i=0;i<d.length;i+=8000)s.add(d[i]+','+d[i+1]+','+d[i+2]);return s.size})"""
with sync_playwright() as p:
    b=p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
    for (w,h) in SIZES:
        ctx,pg,fr=new_page(b,ed,w,h)
        fr.evaluate("localStorage.setItem(EDICAO.aberturaKey,'1'); Abertura.skip()"); pg.wait_for_timeout(700)
        fr.evaluate(SETUP); pg.wait_for_timeout(500)
        fr.fill("#sql-input", fr.evaluate("LEVELS[LEVELS.length-1].expectedQuery")); fr.click("#btn-run")
        vids=set()
        for _ in range(150):
            pg.wait_for_timeout(300)
            if fr.evaluate("Finale.aberto()"): break
            v=fr.evaluate("(()=>{const v=document.querySelector('.vp-video');return VideoPlayer.active()&&v?v.currentSrc.split('/').pop():''})()")
            if v: vids.add(v); pg.wait_for_timeout(1200); fr.locator("body").press("Escape")
            elif fr.evaluate("Cutscene.isActive()"): fr.locator("body").press("Escape")
        r.check(fr.evaluate("Finale.aberto()"), f"{w}x{h}: final abre depois da última fase")
        r.check(len(vids)>0, f"{w}x{h}: vídeo do clímax tocou ({', '.join(vids)})")
        if w<h: r.check(any(v.endswith('_v.mp4') for v in vids), f"{w}x{h}: celular em pé usa o vídeo vertical")
        for etapa in range(4):
            pg.wait_for_timeout(2600)
            pg.screenshot(path=f"{__import__('lib').CAP}/fin_{ed}_{w}x{h}_{etapa}.png")
            sw=fr.evaluate("document.documentElement.scrollWidth")
            r.check(sw<=w, f"{w}x{h} etapa {etapa}: sem rolagem lateral ({sw})")
            if etapa==1:
                r.check(fr.evaluate(NONBLANK+"('fin-cert-canvas')")>20, f"{w}x{h}: certificado aparece no final (dentro do site)")
            if etapa==2:
                r.check(fr.evaluate(NONBLANK+"('fin-story')")>20, f"{w}x{h}: imagem do Story desenhada")
                post=fr.evaluate("document.getElementById('fin-post').innerText")
                r.check("@koraedutech" in post and "#koraedutech" in post, f"{w}x{h}: texto pronto com @koraedutech e #koraedutech")
                if w==1366:
                    with pg.expect_download(timeout=15000) as d: fr.click(".fin-share [data-acao=story]")
                    r.check(d.value.suggested_filename.startswith("story-queryzero"), f"baixar Story: {d.value.suggested_filename}")
                    with pg.expect_download(timeout=20000) as d: fr.click(".fin-share [data-acao=cert]")
                    r.check(d.value.suggested_filename.endswith(".png"), f"baixar certificado no final: {d.value.suggested_filename}")
                    fr.click(".fin-share [data-acao=copiar]"); pg.wait_for_timeout(500)
                    t=fr.evaluate("document.getElementById('toast-host').innerText")
                    r.check(("copiado" in t) or ("Selecione" in t), f"copiar texto responde ({t.strip()[:50]})")
            if etapa<3: fr.evaluate("Finale.avancar()")
        if w==1366:
            nxt=fr.evaluate("[...document.querySelectorAll('.fin-curso')].map(b=>b.getAttribute('onclick'))")
            r.check(len(nxt)==2, f"próxima missão com 2 cursos: {nxt}")
        tipos=[m["tipo"] for m in pg.evaluate("window.__posts")]
        r.check(tipos.count("concluido")==1, f"{w}x{h}: aviso de conclusão enviado uma vez ({tipos.count('concluido')})")
        errs=list(pg._errs); r.check(not errs, f"{w}x{h}: sem erro de console ({errs[:2]})")
        ctx.close()
    b.close()
print(f"{ed}: {len(r.ok)} ok, {len(r.fail)} falhas")
for f in r.fail: print("  -",f)
