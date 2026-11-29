# Fluxo do aluno no ambiente do site (iframe isolado + armazenamento do site)
import sys, json
from lib import *
from playwright.sync_api import sync_playwright
ed=sys.argv[1]; r=R()
def esc(fr): fr.locator("body").press("Escape")
with sync_playwright() as p:
    b=p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
    ctx,pg,fr=new_page(b,ed)
    # 1. Abertura na primeira visita
    pg.wait_for_timeout(800)
    r.check(fr.evaluate("!document.getElementById('abertura-gate').hidden"), "abertura aparece na 1ª visita")
    fr.click("#abertura-go")
    vid=None
    for _ in range(40):
        pg.wait_for_timeout(250)
        st=fr.evaluate("(()=>{const v=document.querySelector('.vp-video');return {on:VideoPlayer.active(),src:v&&v.currentSrc,t:v?v.currentTime:0}})()")
        if st["on"] and st["t"]>0.5: vid=st; break
    r.check(bool(vid), f"vídeo da abertura toca dentro do iframe do site ({vid and vid['src'].split('/')[-1]})")
    skip_cinema(fr,pg,"Cutscene.isActive()",10) if False else None
    # pula vídeo e espera falas
    if fr.evaluate("VideoPlayer.active()"): esc(fr)
    pg.wait_for_timeout(1500)
    r.check(fr.evaluate("Cutscene.isActive()"), "história da abertura começa depois do vídeo")
    esc(fr); pg.wait_for_timeout(1200)
    r.check(fr.evaluate("document.getElementById('abertura-gate').dataset.phase")=="title", "Esc leva à tela de título")
    fr.locator("body").press("Enter"); pg.wait_for_timeout(1200)
    r.check(fr.evaluate("document.getElementById('abertura-gate').hidden"), "START leva ao menu")
    r.check(fr.evaluate("!!document.querySelector('[onclick=\"Abertura.replay()\"]') && document.querySelector('[onclick=\"Abertura.replay()\"]').offsetParent!==null"), "botão 'Rever a abertura' visível no menu")
    # 2. Nome da conta, travado
    r.check(fr.evaluate("document.getElementById('player-name-field').readOnly && document.getElementById('player-name-field').value")=="Ana Beatriz Souza" or False, "nome vem da conta do site e fica travado")
    # 3. Novo jogo
    fr.click("#btn-start-new"); pg.wait_for_timeout(800)
    skip_cinema(fr,pg,"!VideoPlayer.active()&&!Cutscene.isActive()")
    pg.wait_for_timeout(600)
    # aula guiada (26/11/2026): abre na 1ª fase com conceito novo; Esc volta à fase
    if fr.evaluate("typeof Guia!=='undefined' && Guia.ativa()"):
        r.check(True, "aula guiada abre antes dos exercícios")
        esc(fr); pg.wait_for_timeout(400)
    if ed=="avancado":
        r.check(fr.evaluate("Nav.visibleModals().length>0"), "Avançado: Base rápida aparece ao começar")
        esc(fr); pg.wait_for_timeout(400)
        r.check(fr.evaluate("Nav.visibleModals().length==0"), "Esc fecha a Base rápida")
        pg.wait_for_timeout(600)
        r.check(fr.evaluate("Guia.ativa()"), "Avançado: a aula guiada abre depois da Base rápida")
        esc(fr); pg.wait_for_timeout(400)
    r.check(fr.evaluate("currentLevelIndex")==0, "jogo começa na fase 1")
    # 4. Cadeado
    fr.evaluate("tryOpenLevel(2)"); pg.wait_for_timeout(300)
    r.check(fr.evaluate("currentLevelIndex")==0, "fase 3 bloqueada enquanto a 1 não foi feita")
    # 5. Resposta errada
    fr.fill("#sql-input","SELECT 1;"); fr.click("#btn-run"); pg.wait_for_timeout(700)
    r.check(not fr.evaluate("completedLevels.has(0)"), "resposta errada não conclui a fase")
    # 6. Resposta certa (Ctrl+Enter)
    q=fr.evaluate("LEVELS[0].expectedQuery || ''")
    fr.fill("#sql-input",q); fr.locator("#sql-input").press("Control+Enter"); pg.wait_for_timeout(1200)
    r.check(fr.evaluate("completedLevels.has(0)"), "resposta certa conclui a fase (Ctrl+Enter)")
    tipos=[m["tipo"] for m in pg.evaluate("window.__posts")]
    r.check("pontuacao" in tipos, f"pontuação enviada ao site (mensagens: {sorted(set(tipos))})")
    r.check(fr.evaluate("isLevelUnlocked(1)"), "fase 2 destrava")
    # 7. Recarregar: progresso guardado pelo site
    pg.reload(); fr=frame(pg); pg.wait_for_timeout(1200)
    r.check(fr.evaluate("document.getElementById('abertura-gate').hidden"), "2ª visita abre direto no menu (sem abertura)")
    r.check(fr.evaluate("completedLevels.has(0)"), "progresso volta depois de recarregar")
    r.check("FASE 2" in fr.evaluate("document.getElementById('btn-start-continue').textContent"), "botão Continuar aponta a fase 2")
    fr.click("#btn-start-continue"); pg.wait_for_timeout(800)
    # 8. Prova rápida do capítulo 1
    fr.evaluate("QuickTest.start(0)"); pg.wait_for_timeout(600)
    r.check(fr.evaluate("QuickTest.active() && currentLevelIndex==4"), "prova rápida abre o desafio final do capítulo")
    fr.fill("#sql-input", fr.evaluate("LEVELS[4].expectedQuery")); fr.click("#btn-run"); pg.wait_for_timeout(1500)
    r.check(fr.evaluate("[0,1,2,3,4].every(i=>completedLevels.has(i))"), "aprovação na prova rápida destrava o capítulo")
    r.check(fr.evaluate("isLevelUnlocked(5)"), "capítulo seguinte abre")
    # 9. Janelas: botão Voltar e Esc
    abre={"certificado":"KoraCert.open()","conquistas":"Achievements.open()","desafio":"Challenge.open()","projetos":"Projects.open()","cenas":"openScenes()","portfolio":"Portfolio.open()"}
    for nome,js in abre.items():
        try:
            fr.evaluate(js); pg.wait_for_timeout(400)
            n=fr.evaluate("Nav.visibleModals().length")
            temback=fr.evaluate("(()=>{const m=Nav.visibleModals().pop();return !!(m&&m.querySelector('.back-btn'))})()")
            esc(fr); pg.wait_for_timeout(300)
            r.check(n>0 and temback and fr.evaluate("Nav.visibleModals().length")==0, f"janela {nome}: tem Voltar e fecha com Esc")
        except Exception as e:
            r.check(False, f"janela {nome}: erro {e}")
    # Esc na fase volta ao menu
    esc(fr); pg.wait_for_timeout(400)
    r.check(fr.evaluate("!document.getElementById('start-screen').hidden"), "Esc no jogo volta ao menu sem perder progresso")
    r.check(fr.evaluate("completedLevels.size")>=5, "progresso mantido após voltar ao menu")
    # 10. Modo relâmpago
    fr.click("#btn-start-continue"); pg.wait_for_timeout(500)
    fr.evaluate("Score.toggleRelampago()"); pg.wait_for_timeout(300)
    r.check(fr.evaluate("!!Save.get().relampago"), "modo relâmpago liga")
    fr.evaluate("Score.toggleRelampago()")
    errs=[e for e in pg._errs]
    r.check(not errs, f"sem erro de console ({errs[:3]})")
    ctx.close(); b.close()
print(f"{ed}: {len(r.ok)} ok, {len(r.fail)} falhas")
for f in r.fail: print("  -",f)
