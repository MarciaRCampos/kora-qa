"""Certificado avisa o site (tipo 'certificado'), endereço do QR e tela cheia nas telas de cinema."""
import sys, re, datetime
import lib
from lib import R
from playwright.sync_api import sync_playwright
r = R()
SET_ALL = """(n=>{for(let i=0;i<n;i++){completedLevels.add(i);Save.markCompleted(LEVELS[i].id);} restoreProgress(); Save.persist(); hideStartScreen(); gameStarted=true; loadLevel(0,{silent:true});})(LEVELS.length)"""
HOJE = datetime.date.today().isoformat()
def posts(pg): return pg.evaluate("window.__posts.filter(p=>p.tipo==='certificado')")
def qr_text(fr):
    # decodifica o texto do QR a partir do link guardado no HTML do certificado
    return fr.evaluate("(()=>{const h=document.getElementById('kc-host');return h?h.querySelector('.verif .txt').innerText:''})()")
with sync_playwright() as p:
    b = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
    for ed in [__import__("lib").ED]:
        for verif in [None, "https://www.koraedutech.com.br/verificar/"]:
            lib.BASE = __import__("lib").RAIZ + "site-sim.html?sb=novo" + ("&verif=" + verif if verif else "")
            ctx, pg, fr = lib.new_page(b, ed)
            fr.evaluate("localStorage.setItem(EDICAO.aberturaKey,'1'); Abertura.skip()"); pg.wait_for_timeout(600)
            fr.evaluate(SET_ALL); pg.wait_for_timeout(300)
            if ed == "gratis": levels = ["basico", "intermediario"]
            else:
                for pid in fr.evaluate("PROJECTS.map(p=>p.id)"):
                    fr.evaluate(f"(pid=>{{const P=PROJECTS.find(p=>p.id===pid); P.tasks.forEach((t,i)=>{{ const s=Save.get(); s.projects=s.projects||{{}}; }});}})('{pid}')")
                # faz os projetos pela interface (rápido)
                for pid in fr.evaluate("PROJECTS.map(p=>p.id)"):
                    n = fr.evaluate(f"PROJECTS.find(p=>p.id==='{pid}').tasks.length")
                    fr.evaluate("Projects.open()"); fr.evaluate(f"Projects.start ? Projects.start('{pid}') : Projects.openProject('{pid}')")
                    for i in range(n):
                        fr.evaluate(f"Projects.openProject('{pid}')"); fr.evaluate(f"Projects.openTask({i})")
                        fr.fill("#proj-sql", fr.evaluate(f"PROJECTS.find(p=>p.id==='{pid}').tasks[{i}].expectedQuery")); fr.evaluate("Projects.run()"); pg.wait_for_timeout(120)
                    fr.evaluate("Projects.close()")
                levels = ["avancado", "portfolio"]
            r.check(fr.evaluate("KoraCert.earned()") == levels, f"{ed}: níveis liberados {levels}")
            fr.evaluate("KoraCert.open()"); pg.wait_for_timeout(400)
            for k in levels:
                fr.evaluate(f"KoraCert.choose('{k}')"); pg.wait_for_timeout(1300)
                code = fr.evaluate("document.getElementById('cert-canvas').dataset.code")
                txt = qr_text(fr)
                horas = fr.evaluate(f"(()=>{{const t=document.querySelector('#kc-host .meta').innerText;return t}})()")
                base = (verif or "https://koraedutech.com.br/verificar").rstrip("/")
                label = re.sub(r"^(https?://)?(www\.)?", "", base)
                r.check(re.fullmatch(r"KE-[0-9A-F]{4}-[0-9A-F]{4}", code or "") is not None, f"{ed}/{k}: código no formato KE-XXXX-XXXX ({code})")
                r.check(label in txt and code in txt, f"{ed}/{k}: 'verifique em' {label} + código")
                r.check(fr.evaluate(f"Site.verifyUrl('{code}')") == f"{base}/{code}", f"{ed}/{k}: QR leva a {base}/{code}")
                ps = [x for x in posts(pg) if x["nivel"] == k]
                r.check(len(ps) == 1, f"{ed}/{k}: aviso ao site enviado 1 vez ({len(ps)})")
                if ps:
                    m = ps[0]
                    r.check(m["codigo"] == code and m["data"] == HOJE and m["jogo"] == fr.evaluate("KORA.game"), f"{ed}/{k}: código, data e jogo iguais ao certificado ({m})")
                    r.check(f"carga horária: {m['horas']} h" in horas and ("concluído em " + "/".join(HOJE.split("-")[::-1])) in horas, f"{ed}/{k}: horas e data iguais às do certificado")
            # mostrar de novo não reenvia
            for k in levels:
                fr.evaluate(f"KoraCert.choose('{k}')"); pg.wait_for_timeout(600)
            fr.evaluate("KoraCert.draw()"); pg.wait_for_timeout(800)
            r.check(len(posts(pg)) == len(levels), f"{ed}: não reenvia na mesma sessão ({len(posts(pg))})")
            r.check(not pg._errs, f"{ed}: sem erros {pg._errs[:2]}")
            ctx.close()
        # tela cheia na abertura, cenas, vídeo e final (moldura com allow=fullscreen)
        lib.BASE = __import__("lib").RAIZ + "site-sim.html?sb=novo"
        ctx, pg, fr = lib.new_page(b, ed)
        pg.wait_for_timeout(800)
        r.check(fr.evaluate("!document.getElementById('abertura-gate').hidden"), f"{ed}: abertura aparece na 1ª visita")
        btn = fr.locator("#abertura-gate .qz-fullscreen")
        r.check(btn.is_visible(), f"{ed}: botão Tela cheia visível no portão da abertura")
        btn.click(); pg.wait_for_timeout(600)
        r.check(pg.evaluate("!!document.fullscreenElement"), f"{ed}: Tela cheia abre a partir da abertura")
        r.check("Sair" in btn.inner_text(), f"{ed}: botão muda para 'Sair da tela cheia'")
        r.check(fr.evaluate("document.getElementById('abertura-gate').dataset.phase") == "power", f"{ed}: tela cheia não avança a abertura")
        btn.click(); pg.wait_for_timeout(600)
        r.check(pg.evaluate("!document.fullscreenElement"), f"{ed}: sai da tela cheia")
        fr.click("#abertura-go"); pg.wait_for_timeout(1500)
        r.check(btn.is_visible(), f"{ed}: botão continua visível durante a abertura")
        fr.evaluate("Abertura.skip()"); pg.wait_for_timeout(800)
        fr.click("#btn-start-new"); pg.wait_for_timeout(1500)
        for _ in range(40):
            if fr.evaluate("VideoPlayer.active()||Cutscene.isActive()"): break
            pg.wait_for_timeout(250)
        if fr.evaluate("VideoPlayer.active()"):
            vb = fr.locator(".vp-controls .qz-fullscreen")
            r.check(vb.is_visible(), f"{ed}: botão Tela cheia no vídeo")
            vb.click(); pg.wait_for_timeout(500)
            r.check(pg.evaluate("!!document.fullscreenElement") and fr.evaluate("VideoPlayer.active()"), f"{ed}: tela cheia no vídeo sem pular o vídeo")
            vb.click(); pg.wait_for_timeout(400)
            fr.locator("body").press("Escape"); pg.wait_for_timeout(600)
        for _ in range(20):
            if fr.evaluate("Cutscene.isActive()"): break
            pg.wait_for_timeout(250)
        if fr.evaluate("Cutscene.isActive()"):
            cb = fr.locator(".cine-actions .qz-fullscreen")
            before = fr.evaluate("document.querySelector('.cine-text').innerText")
            r.check(cb.is_visible(), f"{ed}: botão Tela cheia nas cenas")
            cb.click(); pg.wait_for_timeout(500)
            r.check(pg.evaluate("!!document.fullscreenElement"), f"{ed}: tela cheia nas cenas")
            pg.wait_for_timeout(300)
            s1 = fr.evaluate("JSON.stringify(GameAudio.flags())")
            fr.locator(".cine-actions .cine-sound").click(); pg.wait_for_timeout(200)
            r.check(fr.evaluate("JSON.stringify(GameAudio.flags())") != s1, f"{ed}: botão Som das cenas continua funcionando")
            cb.click(); pg.wait_for_timeout(300)
        r.check(not pg._errs, f"{ed}: sem erros na tela cheia {pg._errs[:2]}")
        ctx.close()
    print(f"verificação/tela cheia: {len(r.ok)} ok, {len(r.fail)} falhas")
    for f in r.fail: print(" -", f)
    b.close()
