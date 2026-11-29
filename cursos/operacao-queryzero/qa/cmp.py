import sys, base64
from playwright.sync_api import sync_playwright
ed=sys.argv[1] if len(sys.argv)>1 else "gratis"
F={"gratis":"operacao-queryzero.html","avancado":"operacao-queryzero-avancado.html"}[ed]
SET="""(n=>{for(let i=0;i<n;i++){completedLevels.add(i);Save.markCompleted(LEVELS[i].id);} restoreProgress(); Save.persist(); hideStartScreen(); gameStarted=true;})(LEVELS.length)"""
with sync_playwright() as p:
    for bt in [p.chromium, p.webkit]:
        b=bt.launch(); pg=b.new_page(viewport={"width":1366,"height":900})
        pg.add_init_script('window.__MESTRES_GRIOTS__={completo:true,nome:"Ana Beatriz Souza dos Santos Oliveira",videosBase:"videos/"};localStorage.setItem("mg_queryzero_abertura_v1","1");localStorage.setItem("mg_queryzero_avancado_abertura_v1","1");')
        pg.goto(__import__("lib").RAIZ + ""+F); pg.wait_for_function("window.engine&&window.engine.SQL",timeout=30000)
        pg.evaluate(SET)
        if ed=="avancado":
            pg.evaluate("""(()=>{const s=Save.get().projects; PROJECTS.forEach(p=>{s.solutions[p.id]={}; p.tasks.forEach((t,i)=>s.solutions[p.id][i]=t.expectedQuery); s.repos[p.id]='github.com/anabeatriz/'+p.id;}); Save.persist();})()""")
        pg.evaluate("KoraCert.open()"); pg.wait_for_timeout(3000)
        for k in pg.evaluate("KoraCert.earned()"):
            pg.evaluate(f"KoraCert.choose('{k}')"); pg.wait_for_timeout(3500)
            novo=pg.evaluate("document.getElementById('cert-canvas').toDataURL('image/png')")
            open(f"{__import__('lib').CAP}/novo_{bt.name}_{ed}_{k}.png","wb").write(base64.b64decode(novo.split(",")[1]))
            if bt.name=="chromium":
                ref=pg.evaluate("""(async()=>{const c=await html2canvas(document.getElementById('kc-host').firstElementChild,{scale:1,width:1080,height:1350,backgroundColor:null,logging:false,useCORS:true});return c.toDataURL('image/png')})()""")
                open(f"{__import__('lib').CAP}/ref_{ed}_{k}.png","wb").write(base64.b64decode(ref.split(",")[1]))
        b.close()
# referência nativa: o próprio HTML do certificado fotografado pelo navegador
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={"width":1200,"height":1400})
    pg.add_init_script('window.__MESTRES_GRIOTS__={completo:true,nome:"Ana Beatriz Souza dos Santos Oliveira",videosBase:"videos/"};localStorage.setItem("mg_queryzero_abertura_v1","1");localStorage.setItem("mg_queryzero_avancado_abertura_v1","1");')
    pg.goto(__import__("lib").RAIZ + ""+F); pg.wait_for_function("window.engine&&window.engine.SQL",timeout=30000)
    pg.evaluate(SET); pg.evaluate("KoraCert.open()"); pg.wait_for_timeout(3000)
    k=pg.evaluate("KoraCert.earned()")[-1]
    pg.evaluate(f"KoraCert.choose('{k}')"); pg.wait_for_timeout(3500)
    pg.evaluate("(()=>{const h=document.getElementById('kc-host');h.style.left='0px';h.style.zIndex='99999';document.querySelectorAll('.modal-backdrop').forEach(m=>m.style.display='none')})()")
    pg.wait_for_timeout(500)
    pg.locator("#kc-host > .kc").screenshot(path=f"{__import__('lib').CAP}/nativo_{ed}_{k}.png")
    b.close()
