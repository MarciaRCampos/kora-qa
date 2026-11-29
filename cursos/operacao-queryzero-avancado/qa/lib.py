import json, time, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ambiente
# Servidor local, jogo, edição e pasta de capturas: ver ambiente.py (o jogo vem de KORA_JOGO).
RAIZ=ambiente.RAIZ
BASE=RAIZ+"site-sim.html"
ED=ambiente.ED
CAP=str(ambiente.CAPTURAS)
JOGO_URI=ambiente.JOGO.as_uri()
FILES=dict(ambiente.NOMES)
SIZES=[(1366,768),(390,844),(844,390),(740,360)]
class R:
    def __init__(s): s.ok=[]; s.fail=[]
    def check(s,cond,msg):
        (s.ok if cond else s.fail).append(msg)
        if not cond: print("   FALHA:",msg,flush=True)
        return cond
def frame(pg, timeout=20):
    t=time.time()
    while time.time()-t<timeout:
        fs=[f for f in pg.frames if f!=pg.main_frame]
        if fs:
            try:
                if fs[0].evaluate("typeof Save!=='undefined' && !!(window.engine&&window.engine.SQL)"): return fs[0]
            except Exception: pass
        pg.wait_for_timeout(300)
    raise RuntimeError("jogo não carregou")
def new_page(b, ed, w=1366, h=768, nome="Ana Beatriz Souza", reduce=False, fresh=True):
    ctx=b.new_context(viewport={"width":w,"height":h}, has_touch=(w<900), reduced_motion=("reduce" if reduce else "no-preference"), accept_downloads=True)
    pg=ctx.new_page(); pg._errs=[]
    pg.on("pageerror",lambda e: pg._errs.append("pageerror: "+str(e)))
    pg.on("console",lambda m: pg._errs.append(m.text) if m.type=="error" else None)
    import lib as _l; B=_l.BASE; url=B+("&" if "?" in B else "?")+"jogo="+FILES[ed]+("" if nome is None else "&nome="+nome)
    pg.goto(url)
    return ctx,pg,frame(pg)
def skip_cinema(fr, pg, until, tries=80):
    for _ in range(tries):
        if fr.evaluate(until): return True
        if fr.evaluate("VideoPlayer.active()||Cutscene.isActive()"): pg.keyboard.press("Escape")
        pg.wait_for_timeout(300)
    return fr.evaluate(until)
