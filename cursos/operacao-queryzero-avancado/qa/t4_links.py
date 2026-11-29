import sys
sys.path.insert(0,__import__("os").path.dirname(__import__("os").path.abspath(__file__)))
import lib
from lib import *
from playwright.sync_api import sync_playwright
r=R()
PAGINA="<script>let r;try{localStorage.setItem('a','1');r='SITE OK'}catch(e){r='BLOQUEADO'}document.title=r</script>"
SETUP="""(n=>{for(let i=0;i<n;i++){completedLevels.add(i);Save.markCompleted(LEVELS[i].id);} if(EDICAO.id==='avancado'){const s=Save.get().projects;const p=PROJECTS[0];s.solutions[p.id]={};p.tasks.forEach((t,i)=>s.solutions[p.id][i]=t.expectedQuery);} Save.persist(); restoreProgress(); hideStartScreen(); gameStarted=true; loadLevel(0,{silent:true}); Finale.abrir();})(LEVELS.length)"""
with sync_playwright() as p:
    b=p.chromium.launch()
    for sb in ["atual","novo"]:
        lib.BASE=__import__("lib").RAIZ + "site-sim.html?sb="+sb
        ctx,pg,fr=new_page(b,__import__("lib").ED)
        ctx.route(__import__("lib").RAIZ + "jogar/**", lambda rt: rt.fulfill(status=200, content_type="text/html", body=PAGINA))
        fr.evaluate("Abertura.skip()"); pg.wait_for_timeout(700)
        fr.evaluate(SETUP); pg.wait_for_timeout(1500)
        skip_cinema(fr,pg,"Finale.aberto() && !Cutscene.isActive() && !VideoPlayer.active()")
        for _ in range(8):
            if fr.evaluate("!!document.querySelector('.fin-curso') && document.querySelector('.fin-curso').offsetParent!==null"): break
            fr.evaluate("Finale.avancar()"); pg.wait_for_timeout(1800)
        fr.click(".fin-curso >> nth=0"); pg.wait_for_timeout(1500)
        if sb=="atual":
            t=fr.evaluate("document.getElementById('toast-host').innerText")
            r.check("Voltar aos cursos" in t and len(ctx.pages)==1, f"site atual: não abre aba quebrada e orienta o aluno ({t.strip()[:60]})")
        else:
            r.check("/jogar/" in pg.url and pg.title()=="SITE OK", f"com o ajuste no site: a própria aba do site vai para o curso ({pg.url}, {pg.title()})")
        ctx.close()
    # LinkedIn com o ajuste: aba nova sai do isolamento
    lib.BASE=__import__("lib").RAIZ + "site-sim.html?sb=novo"
    ctx,pg,fr=new_page(b,__import__("lib").ED)
    ctx.route("**/*linkedin.com/**", lambda rt: rt.fulfill(status=200, content_type="text/html", body=PAGINA))
    fr.evaluate("Abertura.skip()"); pg.wait_for_timeout(700)
    fr.evaluate(SETUP.replace("Finale.abrir();","")); fr.evaluate("KoraCert.open()"); pg.wait_for_timeout(3000)
    with ctx.expect_page() as pp: fr.click("#cert-modal .btn-gold")
    pp.value.wait_for_load_state(); pp.value.wait_for_timeout(400)
    r.check(pp.value.title()=="SITE OK", f"com o ajuste: LinkedIn abre numa aba normal ({pp.value.title()})")
    ctx.close()
    lib.BASE=__import__("lib").RAIZ + "site-sim.html"
    ctx,pg,fr=new_page(b,__import__("lib").ED)
    ctx.route("**/*linkedin.com/**", lambda rt: rt.fulfill(status=200, content_type="text/html", body=PAGINA))
    fr.evaluate("Abertura.skip()"); pg.wait_for_timeout(700)
    fr.evaluate(SETUP.replace("Finale.abrir();","")); fr.evaluate("KoraCert.open()"); pg.wait_for_timeout(3000)
    with ctx.expect_page() as pp: fr.click("#cert-modal .btn-gold")
    pp.value.wait_for_load_state(); pp.value.wait_for_timeout(400)
    print("   (site atual) LinkedIn abre em aba isolada:", pp.value.title())
    b.close()
print(f"links: {len(r.ok)} ok, {len(r.fail)} falhas")
for f in r.fail: print("  -",f)
