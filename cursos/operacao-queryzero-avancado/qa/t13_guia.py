"""Aula guiada (26/11/2026): percorre a aula nos 4 tamanhos dentro da cópia da página do site,
confere navegação, pare-e-pense, resultado real, fechamento, resumo para consultar e progresso antigo."""
import sys, json, lib
from playwright.sync_api import sync_playwright
ED = sys.argv[1] if len(sys.argv) > 1 else "gratis"
r = lib.R()
def esc(fr): fr.locator("body").press("Escape")
def entrar(fr, pg):
    fr.click("#abertura-go"); pg.wait_for_timeout(600)
    for _ in range(8):
        if fr.evaluate("document.getElementById('abertura-gate').dataset.phase") == "title": break
        esc(fr); pg.wait_for_timeout(600)
    fr.locator("body").press("Enter"); pg.wait_for_timeout(1000)
def geom(fr):
    return fr.evaluate("""() => { const vw = innerWidth, vh = innerHeight; const box = b => { const e = document.getElementById(b); if (!e || e.hidden || e.offsetParent === null) return null; const r = e.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; };
      const pre = document.getElementById('g-pre'), hl = pre && pre.querySelector('.hl'); let hlOk = true;
      if (hl && !document.getElementById('g-code').hidden) { const a = pre.getBoundingClientRect(), b = hl.getBoundingClientRect(); hlOk = b.top >= a.top - 2 && b.top <= a.bottom - 8; }
      return { vw, vh, sw: document.documentElement.scrollWidth, ant: box('g-ant'), prox: box('g-prox'), fim: box('g-fim'), av: box('g-av'), hlOk,
               term: !document.getElementById('g-term').hidden, erro: document.getElementById('g-term').classList.contains('is-erro'), alerta: document.getElementById('g-term').classList.contains('is-alerta'), linhas: document.querySelectorAll('#g-term-body tbody tr').length }; }""")
def dentro(b, g): return b is not None and b[0] >= -1 and b[1] >= -1 and b[2] <= g['vw'] + 1 and b[3] <= g['vh'] + 1
def percorrer(fr, pg, tag, shots=True):
    total = fr.evaluate("Guia.estado().total")
    viu_prever = viu_erro = viu_tabela = False
    for i in range(total):
        pg.wait_for_timeout(100)
        st = fr.evaluate("Guia.estado()"); g = geom(fr)
        ultimo = st['i'] == total - 1
        r.check(g['sw'] <= g['vw'] + 1, f"{tag} q{i+1}: sem rolagem lateral ({g['sw']} > {g['vw']})")
        r.check(dentro(g['ant'], g), f"{tag} q{i+1}: Anterior inteiro na tela")
        r.check(dentro(g['fim'] if ultimo else g['prox'], g), f"{tag} q{i+1}: {'Continuar' if ultimo else 'Próximo'} inteiro na tela")
        r.check((g['fim'] is None) != ultimo, f"{tag} q{i+1}: Continuar só no último quadro")
        r.check(g['av'] is not None and g['av'][1] >= 0, f"{tag} q{i+1}: rosto do personagem visível")
        r.check(g['hlOk'], f"{tag} q{i+1}: linha destacada visível no painel")
        if g['term']:
            if g['erro'] or g['alerta']: viu_erro = True
            elif g['linhas'] > 0: viu_tabela = True
        if shots and (i in (0, 6, 12) or ultimo): pg.screenshot(path=f"{__import__('lib').CAP}/guia_{ED}_{tag}_q{i+1}.png")
        if ultimo: break
        fr.click("#g-prox"); pg.wait_for_timeout(60)
        st2 = fr.evaluate("Guia.estado()")
        if st2['i'] == st['i']:
            if not st2['revelou']:
                viu_prever = True
                fr.click("#g-prox"); pg.wait_for_timeout(60)
                r.check(fr.evaluate("Guia.estado().i") == st['i'] and fr.evaluate("!document.getElementById('g-prever-txt').hidden"), f"{tag} q{i+1}: pare-e-pense mostra a resposta antes de avançar")
            fr.click("#g-prox"); pg.wait_for_timeout(60)
        r.check(fr.evaluate("Guia.estado().i") == st['i'] + 1, f"{tag} q{i+1}: avança para o próximo quadro")
    r.check(viu_prever and viu_erro and viu_tabela, f"{tag}: aula teve pare-e-pense, erro ao vivo e tabela de resultado")
    return total

with sync_playwright() as p:
    b = p.chromium.launch()
    for (w, h) in lib.SIZES:
        tag = f"{w}x{h}"
        ctx, pg, fr = lib.new_page(b, ED, w, h)
        entrar(fr, pg)
        fr.click("#btn-start-new"); pg.wait_for_timeout(800)
        lib.skip_cinema(fr, pg, "Guia.ativa() || (!VideoPlayer.active() && !Cutscene.isActive() && !document.querySelector('.br-modal:not([hidden])'))")
        pg.wait_for_timeout(600)
        if ED == "avancado" and not fr.evaluate("Guia.ativa()"):
            # Avançado: a Base rápida aparece antes; fecha e a aula abre em seguida
            for _ in range(5):
                if fr.evaluate("Guia.ativa()"): break
                esc(fr); pg.wait_for_timeout(700)
        r.check(fr.evaluate("Guia.ativa()"), f"{tag}: aula guiada abre sozinha na 1ª fase com conceito novo")
        total = percorrer(fr, pg, tag)
        # teclado: ← volta, → avança (no computador)
        if w == 1366:
            fr.locator("body").press("ArrowLeft"); pg.wait_for_timeout(100)
            r.check(fr.evaluate("Guia.estado().i") == total - 2, "seta ← volta um quadro")
            fr.locator("body").press("ArrowRight"); pg.wait_for_timeout(100); fr.locator("body").press("ArrowRight"); pg.wait_for_timeout(100)
        fr.click("#g-fim") if fr.evaluate("Guia.ativa()") else None; pg.wait_for_timeout(500)
        r.check(not fr.evaluate("Guia.ativa()"), f"{tag}: Continuar fecha a aula")
        r.check(fr.evaluate("document.getElementById('theory-content').style.display") == "block" and fr.evaluate("!document.getElementById('theory-selo').hidden"), f"{tag}: depois da aula abre o Resumo para consultar")
        r.check("Resumo para consultar" in fr.evaluate("document.getElementById('theory-title-preview').textContent"), f"{tag}: botão do conceito diz Resumo para consultar")
        r.check(fr.evaluate("Save.guiaSeen(LEVELS[0].id)"), f"{tag}: aula vista fica salva")
        pg.screenshot(path=f"{__import__('lib').CAP}/guia_{ED}_{tag}_depois.png")
        # rever pela fase e fechar com Esc
        fr.click("#btn-guia"); pg.wait_for_timeout(300)
        r.check(fr.evaluate("Guia.ativa()"), f"{tag}: botão Rever a aula guiada abre a aula")
        esc(fr); pg.wait_for_timeout(300)
        r.check(not fr.evaluate("Guia.ativa()"), f"{tag}: Esc fecha a aula e volta à fase")
        outras = fr.evaluate("LEVELS.map((l,i)=>GUIAS[l.id]?i:-1).filter(i=>i>0)")
        for idx in outras:
            fr.evaluate(f"Guia.abrir({idx})"); pg.wait_for_timeout(200)
            percorrer(fr, pg, f"{tag}-f{idx+1}", shots=(w in (390, 740)))
            fr.click("#g-fim"); pg.wait_for_timeout(200)
            r.check(not fr.evaluate("Guia.ativa()"), f"{tag}-f{idx+1}: Continuar fecha a aula")
        r.check(not pg._errs, f"{tag}: sem erros no console {pg._errs[:2]}")
        ctx.close()
    # progresso antigo (sem o campo guias): nada se perde e a aula não é forçada em fase concluída
    ctx, pg, fr = lib.new_page(b, ED, 1366, 768)
    key = fr.evaluate("EDICAO.saveKey"); ids = fr.evaluate("LEVELS.slice(0,6).map(l=>l.id)")
    antigo = {"completed": ids, "solutions": {str(i): "SELECT 1;" for i in ids}, "treasures": [], "scenes": [fr.evaluate("EDICAO.introCena")], "settings": {"music": True, "sfx": True, "voice": False},
              "points": 1234, "combo": 0, "bestCombo": 3, "streak": {"last": None, "count": 0, "best": 0}, "chapterMedals": [0], "quick": [], "projects": {"active": None, "solutions": {}, "repos": {}, "done": []}, "interview": None, "relampago": False, "startedAt": 1, "updatedAt": 1}
    pg.evaluate("([k,v,j]) => sessionStorage.setItem('prog_'+j, JSON.stringify({[k]: v, [EDICAO_AB]: '1'}))".replace("[EDICAO_AB]", "'mg_queryzero_abertura_v1'" if ED == "gratis" else "'mg_queryzero_avancado_abertura_v1'"), [key, json.dumps(antigo), lib.FILES[ED]])
    pg.reload(); fr = lib.frame(pg); pg.wait_for_timeout(1200)
    r.check(fr.evaluate("Save.get().completed.length") == 6 and fr.evaluate("Save.get().points") == 1234, "progresso antigo carregado sem perdas (6 fases, pontos)")
    fr.click("#btn-start-continue"); pg.wait_for_timeout(1200)
    lib.skip_cinema(fr, pg, "Guia.ativa() || (!VideoPlayer.active() && !Cutscene.isActive())")
    r.check(fr.evaluate("currentLevelIndex") == 6, "Continuar leva à fase 7 (primeira não feita)")
    r.check(fr.evaluate("Save.get().completed.length") == 6, "fases feitas continuam feitas")
    fr.evaluate("loadLevel(0)"); pg.wait_for_timeout(500)
    r.check(not fr.evaluate("Guia.ativa()"), "fase já concluída não força a aula guiada")
    r.check(fr.evaluate("!document.getElementById('btn-guia').hidden"), "fase concluída mostra o botão para rever a aula")
    r.check(not pg._errs, f"progresso antigo: sem erros no console {pg._errs[:2]}")
    ctx.close(); b.close()
print(f"{ED}: {len(r.ok)} ok, {len(r.fail)} falhas")
