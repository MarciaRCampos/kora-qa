# Projetos pela interface, certificados (níveis), downloads, nome ausente, entrevista
import sys, json
sys.path.insert(0,__import__("os").path.dirname(__import__("os").path.abspath(__file__)))
from lib import *
from playwright.sync_api import sync_playwright
ed=sys.argv[1]; r=R()
SET_ALL="""(n=>{for(let i=0;i<n;i++){completedLevels.add(i);Save.markCompleted(LEVELS[i].id);} restoreProgress(); Save.persist(); hideStartScreen(); gameStarted=true; loadLevel(0,{silent:true});})(LEVELS.length)"""
SET_BASICO="""(()=>{getTierIndexes('basico').forEach(i=>{completedLevels.add(i);Save.markCompleted(LEVELS[i].id);}); restoreProgress(); Save.persist(); hideStartScreen(); gameStarted=true; loadLevel(0,{silent:true});})()"""
def esc(fr): fr.locator("body").press("Escape")
def fazer_projeto(fr,pg,pid):
    n=fr.evaluate(f"PROJECTS.find(p=>p.id==='{pid}').tasks.length")
    fr.evaluate("Projects.open()"); pg.wait_for_timeout(200)
    fr.evaluate(f"Projects.start ? Projects.start('{pid}') : Projects.openProject('{pid}')"); pg.wait_for_timeout(200)
    ok=True
    for i in range(n):
        fr.evaluate(f"Projects.openProject('{pid}')"); fr.evaluate(f"Projects.openTask({i})"); pg.wait_for_timeout(150)
        q=fr.evaluate(f"PROJECTS.find(p=>p.id==='{pid}').tasks[{i}].expectedQuery")
        fr.fill("#proj-sql", q); fr.evaluate("Projects.run()"); pg.wait_for_timeout(250)
        if not fr.evaluate(f"!!Projects.sol('{pid}',{i})"): ok=False; print("    entrega falhou",pid,i)
    fr.evaluate("Projects.close()")
    return ok
def shot_cert(fr,pg,k,tag):
    fr.evaluate(f"KoraCert.choose('{k}')"); pg.wait_for_timeout(1500)
    el=fr.locator("#cert-canvas")
    el.screenshot(path=f"{__import__('lib').CAP}/cert_{tag}_{k}.png")
    blank=fr.evaluate("(()=>{const c=document.getElementById('cert-canvas');const d=c.getContext('2d').getImageData(0,0,c.width,c.height).data;let s=new Set();for(let i=0;i<d.length;i+=4000)s.add(d[i]+','+d[i+1]);return s.size})()")
    return blank>20
with sync_playwright() as p:
    b=p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
    ctx,pg,fr=new_page(b,ed)
    fr.evaluate("localStorage.setItem(EDICAO.aberturaKey,'1'); Abertura.skip()"); pg.wait_for_timeout(700)
    if ed=="gratis":
        fr.evaluate(SET_BASICO); pg.wait_for_timeout(300)
        r.check(fr.evaluate("KoraCert.earned()")==["basico"], "Básico libera ao concluir a trilha Básico")
        fr.evaluate(SET_ALL); pg.wait_for_timeout(300)
        r.check(fr.evaluate("KoraCert.earned()")==["basico","intermediario"], "Intermediário libera ao concluir as 80 fases")
        r.check(fazer_projeto(fr,pg,fr.evaluate("PROJECTS[0].id")), "projeto Central de chamados: todas as entregas pela interface")
    else:
        fr.evaluate(SET_ALL); pg.wait_for_timeout(300)
        r.check(fr.evaluate("KoraCert.earned()")==[], "Avançado sem projeto: nenhum certificado ainda")
        pids=fr.evaluate("PROJECTS.map(p=>p.id)")
        r.check(fazer_projeto(fr,pg,pids[0]), f"projeto {pids[0]}: todas as entregas pela interface")
        r.check(fr.evaluate("KoraCert.earned()")==["avancado"], "Avançado libera com 1 projeto")
        for pid in pids[1:]: r.check(fazer_projeto(fr,pg,pid), f"projeto {pid}: todas as entregas pela interface")
        r.check(fr.evaluate("KoraCert.earned()")==["avancado","portfolio"], "Portfólio completo libera com 3 projetos")
    fr.evaluate("KoraCert.open()"); pg.wait_for_timeout(500)
    r.check(fr.evaluate("document.getElementById('cert-name').readOnly && document.getElementById('cert-name').value")=="Ana Beatriz Souza", "nome do certificado travado, vindo da conta")
    for k in fr.evaluate("KoraCert.earned()"):
        r.check(shot_cert(fr,pg,k,ed), f"certificado {k} desenhado")
    # downloads
    with pg.expect_download(timeout=15000) as d: fr.evaluate("KoraCert.downloadPng()")
    r.check(d.value.suggested_filename.endswith(".png") and "ana-beatriz-souza" in d.value.suggested_filename, f"baixar imagem: {d.value.suggested_filename}")
    with pg.expect_download(timeout=15000) as d: fr.evaluate("KoraCert.downloadPdf()")
    r.check(d.value.suggested_filename.endswith(".pdf"), f"baixar PDF: {d.value.suggested_filename}")
    ctx.route("**/*linkedin.com/**", lambda rt: rt.fulfill(status=200, body="ok", content_type="text/plain"))
    with ctx.expect_page(timeout=10000) as pop: fr.locator("#cert-modal .btn-gold").click()
    try: pop.value.wait_for_url("**linkedin.com/**", timeout=8000)
    except Exception: pass
    r.check("linkedin.com/" in pop.value.url, f"LinkedIn abre em nova aba ({pop.value.url[:70]})")
    pop.value.close()
    esc(fr); pg.wait_for_timeout(300)
    # portfólio
    try:
        fr.evaluate("Portfolio.open()"); pg.wait_for_timeout(400)
        r.check(fr.evaluate("document.getElementById('portfolio-name').value")=="Ana Beatriz Souza", "portfólio já vem com o nome da conta")
        with pg.expect_download(timeout=15000) as d: fr.evaluate("Portfolio.downloadZip()")
        r.check(d.value.suggested_filename.endswith(".zip"), f"portfólio em .zip para o GitHub: {d.value.suggested_filename}")
    except Exception as e: r.check(False, f"zip do portfólio: {e}")
    if ed=="avancado":
        fr.evaluate("Interview.open()"); pg.wait_for_timeout(400)
        txt=fr.evaluate("document.getElementById('interview-modal').innerText")
        r.check("simulação" in txt, "entrevista avisa que é simulação no início")
        for _ in range(12):
            if fr.evaluate("!!document.querySelector('#interview-modal .iv-opt, #interview-modal [onclick^=\"Interview.answer\"]')"):
                fr.evaluate("document.querySelector('#interview-modal [onclick^=\"Interview.answer\"]').click()"); pg.wait_for_timeout(150)
            nx=fr.evaluate("!!document.querySelector('#interview-modal [onclick^=\"Interview.next\"]')")
            if nx: fr.evaluate("document.querySelector('#interview-modal [onclick^=\"Interview.next\"]').click()"); pg.wait_for_timeout(150)
        fim=fr.evaluate("document.getElementById('interview-modal').innerText")
        r.check("simulação" in fim and ("Resultado" in fim or "aprovad" in fim), "fim da entrevista: resultado identificado como simulação")
        esc(fr); esc(fr)
    errs=list(pg._errs); r.check(not errs, f"sem erro de console ({errs[:3]})")
    ctx.close()
    # Sem nome na conta
    ctx,pg,fr=new_page(b,ed,nome=None)
    fr.evaluate("localStorage.setItem(EDICAO.aberturaKey,'1'); Abertura.skip()"); pg.wait_for_timeout(700)
    fr.evaluate(SET_ALL)
    if ed=="avancado":
        fazer_projeto(fr,pg,fr.evaluate("PROJECTS[0].id"))
    fr.evaluate("KoraCert.open()"); pg.wait_for_timeout(700)
    r.check(fr.evaluate("document.getElementById('cert-name').value")=="", "sem nome na conta: campo do certificado vazio")
    fr.evaluate("KoraCert.downloadPng()"); pg.wait_for_timeout(600)
    toast=fr.evaluate("[...document.querySelectorAll('.toast, .platform-toast, [class*=toast]')].map(t=>t.innerText).join(' | ')")
    r.check("entre na sua conta" in toast.lower(), f"sem nome: explica que falta entrar na conta ({toast[:90]})")
    r.check(not fr.evaluate("document.getElementById('player-name-field') && !document.getElementById('player-name-field').readOnly && document.getElementById('player-name-field').offsetParent!==null && document.activeElement===document.getElementById('player-name-field')"), "jogo não exige digitar nome")
    errs=list(pg._errs); r.check(not errs, f"sem erro de console sem nome ({errs[:3]})")
    ctx.close(); b.close()
print(f"{ed}: {len(r.ok)} ok, {len(r.fail)} falhas")
for f in r.fail: print("  -",f)
