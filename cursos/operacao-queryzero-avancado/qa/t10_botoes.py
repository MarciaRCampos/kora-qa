"""Varre TODOS os botões visíveis (tela inicial, cabeçalho/painéis do jogo e 1 nível dentro de cada janela)
no ambiente do site. Cada botão é achado de novo (por contêiner + texto + posição) antes do clique,
porque as telas se redesenham. Para cada clique: sem erro de console, sem rolagem lateral e dá para voltar."""
import sys
import lib
from playwright.sync_api import sync_playwright

ed = sys.argv[1]
W, H = (int(x) for x in (sys.argv[2] if len(sys.argv) > 2 else "1366x768").split("x"))
r = lib.R()
PULAR = ["Apagar progresso", "Tem certeza", "INICIAR MISSÃO", "CONTINUAR", "Toque para começar", "PRESSIONE START"]

LIST = """([root, excl]) => {
  const out = [];
  document.querySelectorAll(root + ' button').forEach(b => {
    if (excl && b.closest(excl)) return;
    const rc = b.getBoundingClientRect(); const cs = getComputedStyle(b);
    let vis = rc.width > 2 && rc.height > 2 && cs.visibility !== 'hidden' && !b.disabled;
    for (let e = b; e && vis; e = e.parentElement) { if (e.hidden || getComputedStyle(e).display === 'none') vis = false; }
    if (!vis) return;
    out.push({ txt: (b.textContent || '').trim().replace(/\\s+/g, ' ').slice(0, 50), aria: b.getAttribute('aria-label') || b.title || '', h: Math.round(rc.height) });
  });
  return out;
}"""
TAG = """([root, excl, txt, n]) => {
  let k = 0, hit = null;
  document.querySelectorAll(root + ' details').forEach(d => { d.open = true; });
  document.querySelectorAll(root + ' button').forEach(b => {
    if (hit || (excl && b.closest(excl))) return;
    const rc = b.getBoundingClientRect(); const cs = getComputedStyle(b);
    let vis = rc.width > 2 && rc.height > 2 && cs.visibility !== 'hidden' && !b.disabled;
    for (let e = b; e && vis; e = e.parentElement) { if (e.hidden || getComputedStyle(e).display === 'none') vis = false; }
    if (!vis) return;
    const t = (b.textContent || '').trim().replace(/\\s+/g, ' ').slice(0, 50);
    if (t === txt) { if (k === n) hit = b; k++; }
  });
  document.querySelectorAll('[data-qa]').forEach(e => e.removeAttribute('data-qa'));
  if (hit) hit.dataset.qa = 'alvo';
  return !!hit;
}"""
STATE = """() => ({
  modais: [...document.querySelectorAll('.modal-backdrop')].filter(m => m.style.display === 'flex').map(m => m.id),
  inicio: !document.getElementById('start-screen').hidden,
  cena: (typeof Cutscene !== 'undefined' && Cutscene.isActive()) || (typeof VideoPlayer !== 'undefined' && VideoPlayer.active()),
  ab: !document.getElementById('abertura-gate').hidden,
  scrollX: document.documentElement.scrollWidth > window.innerWidth + 1
})"""

def esc(fr): fr.locator("body").press("Escape")

def limpar(fr, pg, voltar_inicio):
    for _ in range(15):
        s = fr.evaluate(STATE)
        if fr.evaluate("typeof Guia!=='undefined' && Guia.ativa()"): fr.click("#guia-voltar"); pg.wait_for_timeout(300); continue
        if s["ab"]: fr.evaluate("Abertura.skip()"); pg.wait_for_timeout(500); continue
        if s["cena"]: esc(fr); pg.wait_for_timeout(300); continue
        if s["modais"]: fr.evaluate("Nav.back()"); pg.wait_for_timeout(200); continue
        if fr.evaluate("QuickTest.active()||Review.active()"): fr.evaluate("Nav.back()"); pg.wait_for_timeout(250); continue
        if voltar_inicio and not s["inicio"]: fr.evaluate("showMenu()"); pg.wait_for_timeout(300); continue
        if not voltar_inicio and s["inicio"]: fr.evaluate("continueGame()"); pg.wait_for_timeout(500); continue
        pg.wait_for_timeout(350)   # a aula guiada pode abrir logo depois de a Base rápida fechar
        if fr.evaluate("typeof Guia!=='undefined' && Guia.ativa()"): continue
        return True
    return False

def press(fr, pg, root, excl, txt, n):
    if not fr.evaluate(TAG, [root, excl, txt, n]): return "sumiu"
    try:
        fr.locator('[data-qa="alvo"]').click(timeout=2500)
        return "ok"
    except Exception as e:
        return "erro: " + str(e).split("\n")[0][:90]

def ordinal(lst, i):
    return sum(1 for x in lst[:i] if x["txt"] == lst[i]["txt"])

def testar(fr, pg, root, excl, ctx, voltar_inicio, abrir=None):
    """abrir: função que reabre a janela-mãe (para testar botões internos)."""
    lst = fr.evaluate(LIST, [root, excl])
    for i, b in enumerate(lst):
        nome = b["txt"] or b["aria"]
        if any(p in nome for p in PULAR): continue
        if abrir and (nome.startswith("←") or nome.upper() == "FECHAR"): continue
        if abrir: abrir()
        antes = fr.evaluate(STATE); n_err = len(pg._errs)
        res = press(fr, pg, root, excl, b["txt"], ordinal(lst, i))
        if res == "sumiu" and ("ligad" in b["txt"] or "desligad" in b["txt"]):  # rótulo mudou porque o som foi desligado antes
            print(f"   (rótulo mudou com o som) {ctx} · {nome[:40]!r}", flush=True); continue
        if res == "sumiu" and abrir:  # a janela mudou de vista: o botão é de outra etapa
            print(f"   (não está mais na vista) {ctx} · {nome[:40]!r}", flush=True); continue
        if not r.check(res == "ok", f"{ctx} · '{nome}': {res}"): limpar(fr, pg, voltar_inicio); continue
        pg.wait_for_timeout(500)
        depois = fr.evaluate(STATE)
        novos = pg._errs[n_err:]
        r.check(not novos, f"{ctx} · '{nome}': erros {novos[:2]}")
        r.check(not depois["scrollX"], f"{ctx} · '{nome}': rolagem lateral")
        print(f"   ok {ctx} · {nome[:44]!r} → modais={depois['modais']} inicio={depois['inicio']} cena={depois['cena']}", flush=True)
        novo = [m for m in depois["modais"] if m not in antes["modais"]]
        if not abrir and novo:
            mid = novo[-1]
            def reabrir(mid=mid, txt=b["txt"], n=ordinal(lst, i)):
                limpar(fr, pg, voltar_inicio)
                press(fr, pg, root, excl, txt, n); pg.wait_for_timeout(450)
            testar(fr, pg, f"#{mid}", None, f"{ctx}>{mid}", voltar_inicio, reabrir)
            # o Voltar da própria janela fecha
            reabrir(); fr.evaluate("Nav.back()"); pg.wait_for_timeout(300)
            if fr.evaluate(f"document.getElementById('{mid}').style.display") == "flex": fr.evaluate("Nav.back()"); pg.wait_for_timeout(300)
            r.check(fr.evaluate(f"document.getElementById('{mid}').style.display") != "flex", f"{ctx} · '{nome}': Voltar fecha a janela")
        if not limpar(fr, pg, voltar_inicio): r.check(False, f"{ctx} · '{nome}': não voltou")

with sync_playwright() as p:
    bw = p.chromium.launch()
    ctx, pg, fr = lib.new_page(bw, ed, W, H)
    pg.on("dialog", lambda d: d.dismiss())
    for _ in range(30):
        if fr.evaluate("!document.getElementById('start-screen').hidden && document.getElementById('abertura-gate').hidden"): break
        fr.evaluate("Abertura.skip()"); pg.wait_for_timeout(300)
    lst = fr.evaluate(LIST, ["#start-screen", None])
    print(f"[{ed} {W}x{H}] tela inicial: {len(lst)} botões", flush=True)
    peq = [b["txt"] or b["aria"] for b in lst if b["h"] < (40 if W < 900 else 30)]
    r.check(not peq, f"botões pequenos na tela inicial: {peq}")
    testar(fr, pg, "#start-screen", None, "inicio", True)
    # entra no jogo
    fr.click("#btn-start-new"); pg.wait_for_timeout(800)
    for _ in range(60):
        if fr.evaluate("!Cutscene.isActive() && !VideoPlayer.active() && document.getElementById('start-screen').hidden"): break
        esc(fr); pg.wait_for_timeout(300)
    limpar(fr, pg, False)
    lst = fr.evaluate(LIST, ["#app", ".step-chip"])
    print(f"[{ed}] tela do jogo: {len(lst)} botões (sem as fichas de fase)", flush=True)
    r.check(all(b["txt"] or b["aria"] for b in lst), "todo botão do jogo tem texto ou rótulo")
    testar(fr, pg, "#app", ".step-chip", "jogo", False)
    # fichas de fase: aberta abre, bloqueada avisa e não abre
    limpar(fr, pg, False)
    fr.evaluate("loadLevel(0)"); pg.wait_for_timeout(300)
    n = fr.evaluate("document.querySelectorAll('.step-chip').length")
    r.check(n == fr.evaluate("LEVELS.length"), f"uma ficha por fase ({n})")
    fr.locator(".step-chip.locked").first.click(); pg.wait_for_timeout(400)
    r.check(fr.evaluate("currentLevelIndex") == 0, "ficha bloqueada não abre a fase")
    r.check("bloqueada" in fr.evaluate("document.getElementById('toast-host').innerText"), "ficha bloqueada mostra aviso")
    # teclado
    esc(fr); pg.wait_for_timeout(400)
    r.check(fr.evaluate("!document.getElementById('start-screen').hidden"), "Esc no jogo volta ao menu")
    s1 = fr.evaluate("JSON.stringify(GameAudio.flags())")
    fr.locator("body").press("m"); pg.wait_for_timeout(200)
    s2 = fr.evaluate("JSON.stringify(GameAudio.flags())")
    r.check(s1 != s2, f"tecla M alterna o som")
    fr.locator("body").press("m"); pg.wait_for_timeout(200)
    # segunda visita
    pg.reload(); fr = lib.frame(pg); pg.wait_for_timeout(1500)
    r.check(fr.evaluate("document.getElementById('abertura-gate').hidden"), "2ª visita: abre direto no menu (sem abertura)")
    r.check(fr.evaluate("!document.getElementById('btn-start-continue').hidden"), "2ª visita: botão CONTINUAR")
    r.check(fr.evaluate("!document.getElementById('start-menu').hidden"), "2ª visita: menu da tela inicial")
    lst = fr.evaluate(LIST, ["#start-screen", None])
    peq = [b["txt"] or b["aria"] for b in lst if b["h"] < (40 if W < 900 else 30)]
    r.check(not peq, f"botões pequenos na 2ª visita: {peq}")
    testar(fr, pg, "#start-screen", None, "inicio2", True)
    print(f"\n[{ed} {W}x{H}] {len(r.ok)} ok, {len(r.fail)} falhas")
    for f in r.fail: print("  -", f)
    bw.close()
