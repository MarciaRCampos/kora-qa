"""Tela cheia, créditos, música (todos os climas) e voz embutida, no site e fora dele."""
import sys, os
import lib
from playwright.sync_api import sync_playwright
r = lib.R()
with sync_playwright() as p:
    b = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
    for ed in [__import__("lib").ED]:
        # moldura sem allow=fullscreen (site antigo, ?fs=nao): botão escondido
        base = lib.BASE; lib.BASE = base + "?fs=nao"
        ctx, pg, fr = lib.new_page(b, ed, 1366, 768)
        lib.BASE = base
        fr.evaluate("Abertura.skip()"); pg.wait_for_timeout(600)
        r.check(fr.evaluate("[...document.querySelectorAll('.qz-fullscreen')].every(x=>x.hidden)"), f"{ed}: moldura sem permissão de tela cheia: botão fica escondido")
        ctx.close()
        # dentro do site atual (moldura com allow=fullscreen, desde o commit a86e07d do site): botão aparece
        ctx, pg, fr = lib.new_page(b, ed, 1366, 768)
        fr.evaluate("Abertura.skip()"); pg.wait_for_timeout(600)
        r.check(fr.evaluate("[...document.querySelectorAll('.qz-fullscreen')].some(x=>!x.hidden)"), f"{ed}: no site atual, botão de tela cheia aparece (moldura permite)")
        fr.evaluate("document.getElementById('credits-modal').style.display='flex'"); pg.wait_for_timeout(200)
        txt = fr.evaluate("document.getElementById('credits-modal').innerText")
        r.check("Simon Sinek" in txt and "Círculo Dourado" in txt, f"{ed}: créditos citam o Círculo Dourado de Simon Sinek")
        r.check("ilustrativ" in txt, f"{ed}: créditos dizem que imagens de IA são ilustrativas")
        r.check(fr.evaluate("!!document.querySelector('#credits-modal .back-btn')"), f"{ed}: créditos têm botão Voltar")
        fr.locator("body").press("Escape"); pg.wait_for_timeout(200)
        r.check(fr.evaluate("document.getElementById('credits-modal').style.display")!="flex", f"{ed}: Esc fecha os créditos")
        # música: todos os climas
        fr.evaluate("GameAudio.init(); GameAudio.setMusic(true)"); pg.wait_for_timeout(300)
        moods = sorted(set(["suspense", "mystery", "triumph", "action", fr.evaluate("getGameMood()")]))
        for m in moods:
            fr.evaluate(f"GameAudio.setMood('{m}')"); pg.wait_for_timeout(1100)
            cur = fr.evaluate("GameAudio.currentMood()")
            r.check(cur == m, f"{ed}: clima de música '{m}' toca (atual: {cur}, áudio {fr.evaluate('GameAudio.state()')})")
        r.check(not pg._errs, f"{ed}: sem erros ({pg._errs[:2]})")
        ctx.close()
        # fora do site (arquivo aberto direto): botão aparece e F alterna
        pg = b.new_page(viewport={"width": 1366, "height": 768}); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(lib.JOGO_URI); pg.wait_for_function("window.engine && window.engine.SQL", timeout=30000)
        pg.evaluate("Abertura.skip()"); pg.wait_for_timeout(500)
        r.check(pg.evaluate("[...document.querySelectorAll('.qz-fullscreen')].every(x=>!x.hidden)"), f"{ed}: fora do site, botão de tela cheia aparece")
        pg.locator("body").press("f"); pg.wait_for_timeout(500)
        r.check(pg.evaluate("!!document.fullscreenElement"), f"{ed}: tecla F abre a tela cheia")
        pg.locator("body").press("f"); pg.wait_for_timeout(500)
        r.check(pg.evaluate("!document.fullscreenElement"), f"{ed}: tecla F fecha a tela cheia")
        r.check(not errs, f"{ed}: sem erros fora do site {errs[:2]}")
        pg.close()
    print(f"extras: {len(r.ok)} ok, {len(r.fail)} falhas")
    for f in r.fail: print(" -", f)
    b.close()
