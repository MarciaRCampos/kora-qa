"""Voz das aulas guiadas (26/11/2026): dentro da cópia da página do site, a voz vem de <videosBase>/../aulas/<chave>.mp3,
toca no quadro com gravação, para ao trocar de quadro e ao fechar, e o quadro sem gravação segue só com legenda."""
import sys, lib
from playwright.sync_api import sync_playwright
ED = sys.argv[1] if len(sys.argv) > 1 else "gratis"
r = lib.R()
with sync_playwright() as p:
    b = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
    ctx, pg, fr = lib.new_page(b, ED, 1366, 768)
    pedidos = []
    pg.on("response", lambda resp: pedidos.append((resp.url, resp.status)) if "/aulas/" in resp.url else None)
    fr.evaluate("GameAudio.init && GameAudio.init(); GameAudio.setVoice(true)")
    base = fr.evaluate("Guia.baseVozes()")
    r.check(base.endswith("/aulas/") and base.startswith("http"), f"endereço das vozes vem do site: {base}")
    ids = fr.evaluate("LEVELS.map((l,i)=>GUIAS[l.id]?i:-1).filter(i=>i>=0)")
    tocou = sem = 0
    for idx in ids:
        fr.evaluate(f"Guia.abrir({idx})"); pg.wait_for_timeout(250)
        total = fr.evaluate("Guia.estado().total")
        for i in range(total):
            k = fr.evaluate(f"Guia.chaveVoz(LEVELS[{idx}].id, {i})")
            pg.wait_for_timeout(350)
            falando = fr.evaluate("GameAudio.voicePlaying()")
            if k:
                r.check(falando, f"fase {idx+1} q{i+1}: voz gravada toca ({k})"); tocou += 1
            else:
                r.check(not falando, f"fase {idx+1} q{i+1}: sem gravação, sem voz"); sem += 1
            if i == total - 1: break
            while fr.evaluate(f"Guia.estado().i") == i:
                fr.click("#g-prox"); pg.wait_for_timeout(60)
        fr.click("#g-fim"); pg.wait_for_timeout(200)
        r.check(not fr.evaluate("GameAudio.voicePlaying()"), f"fase {idx+1}: voz para ao fechar a aula")
    falhas = [u for u, s in pedidos if s >= 400]
    r.check(not falhas, f"todos os arquivos pedidos existem ({len(pedidos)} pedidos, falhas: {falhas[:3]})")
    fr.evaluate("GameAudio.setVoice(false)")
    fr.evaluate(f"Guia.abrir({ids[0]})"); pg.wait_for_timeout(400)
    r.check(not fr.evaluate("GameAudio.voicePlaying()"), "com a voz desligada, a aula fica só com legenda")
    r.check(not pg._errs, f"sem erros no console {pg._errs[:2]}")
    print(f"quadros com voz: {tocou}; sem gravação: {sem}")
    b.close()
print(f"{ED}: {len(r.ok)} ok, {len(r.fail)} falhas")
