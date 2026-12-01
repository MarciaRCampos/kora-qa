#!/usr/bin/env python3
"""Tela cheia desde a abertura e aviso de certificado ao site (21/11/2026).
Roda o jogo numa cópia da página /jogar do site: iframe blob com o mesmo sandbox, allow="fullscreen" e o mesmo
shim do storage-shim.ts (window.__MESTRES_GRIOTS__ com verificacaoUrl e window.__KORA_VERIFICA__)."""
import json, re, base64, sys
import numpy as np, cv2
from playwright.sync_api import sync_playwright
import ambiente as A   # jogo (KORA_JOGO), servidor local e pasta de saída
BASE = A.BASE
html = A.html()
falhas = []; ok = lambda c, m: c or falhas.append(m)
TAM = [(1366, 768), (390, 844), (844, 390), (740, 360)]

def pagina(verif, kora, nome='Ana Souza', inicial=None):
    g = {'completo': True, 'nome': nome, 'arquivosBase': BASE}
    if verif: g['verificacaoUrl'] = verif
    shim = "<script>window.__MESTRES_GRIOTS__=" + json.dumps(g) + ";" + (f"window.__KORA_VERIFICA__={json.dumps(kora)};" if kora else "") + \
        "(function(){var m="+json.dumps(inicial or {})+";var s={getItem:k=>k in m?m[k]:null,setItem:(k,v)=>{m[k]=String(v)},removeItem:k=>{delete m[k]},clear:()=>{m={}},key:i=>Object.keys(m)[i]||null,get length(){return Object.keys(m).length}};Object.defineProperty(window,'localStorage',{value:s,configurable:true});})();</script>"
    jogo = html.replace('<head>', '<head>' + shim, 1)
    return """<!doctype html><html><body style="margin:0"><script>
window.msgs=[]; addEventListener('message',e=>{ if(e.data&&e.data.origem) msgs.push(e.data); });
const b=new Blob([%s],{type:'text/html'}); const f=document.createElement('iframe'); f.id='jogo';
f.allow='fullscreen'; f.allowFullscreen=true;
f.sandbox='allow-scripts allow-forms allow-popups allow-modals allow-downloads allow-popups-to-escape-sandbox allow-top-navigation-by-user-activation'; f.style='width:100vw;height:100vh;border:0'; f.src=URL.createObjectURL(b); document.body.appendChild(f);
</script></body></html>""" % json.dumps(jogo).replace("</", "<\\/")

def abrir(b, w, h, verif='https://koraedutech.com.br/verificar', kora='https://koraedutech.com.br/verificar', nome='Ana Souza', inicial=None):
    PAG = A.pagina('_site_tc.html', pagina(verif, kora, nome, inicial))
    pg = b.new_page(viewport={'width': w, 'height': h}); errs = []
    pg.on('console', lambda m: m.type == 'error' and 'koraedutech' not in m.text and errs.append(m.text)); pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.route(re.compile(r'https://(koraedutech|teste\.kora)'), lambda r: r.abort())
    pg.goto(PAG); pg.wait_for_selector('#jogo')
    f = [x for x in pg.frames if x != pg.main_frame] or [None]
    while f[0] is None: pg.wait_for_timeout(200); f = [x for x in pg.frames if x != pg.main_frame] or [None]
    f = f[0]; f.wait_for_selector('#abentrar', timeout=20000)
    return pg, f, errs

def caixa(f, sel): return f.evaluate(f"(()=>{{const e=document.querySelector('{sel}'); if(!e||e.offsetParent===null) return null; const r=e.getBoundingClientRect(); return [r.left,r.top,r.right,r.bottom]}})()")
def cruza(a, b): return a and b and not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])

def _main():
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
        # ---------- 1. tela cheia no portão e durante a abertura, nos 4 tamanhos ----------
        for w, h in TAM:
            tag = f'{w}x{h}'
            pg, f, errs = abrir(b, w, h)
            bt = caixa(f, '#abtela0')
            ok(bt is not None, f'{tag}: portão sem botão Tela cheia')
            if bt:
                ok(bt[0] >= 0 and bt[1] >= 0 and bt[2] <= w and bt[3] <= h, f'{tag}: botão Tela cheia fora da tela {bt}')
                ok(bt[3] - bt[1] >= 36, f'{tag}: botão Tela cheia baixo ({bt[3]-bt[1]:.0f} px)')
                for s in ['#abentrar', '#abpular', '.titulo h1', '.titulo .kora']:
                    ok(not cruza(bt, caixa(f, s)), f'{tag}: botão Tela cheia cobre {s}')
                f.click('#abtela0'); pg.wait_for_timeout(600)
                ok(f.evaluate('!!document.fullscreenElement'), f'{tag}: tela cheia não abriu no portão')
                ok('Sair' in f.inner_text('#abtela0'), f'{tag}: botão não mudou para "Sair da tela cheia"')
                ok(f.evaluate("TELA==='abertura'&&!ABERTURA"), f'{tag}: tocar em Tela cheia mudou a tela do portão')
            f.click('#abentrar'); f.wait_for_function('!!CENA', timeout=15000); pg.wait_for_timeout(900)
            bt2 = caixa(f, '#abtela')
            ok(bt2 is not None, f'{tag}: abertura sem botão Tela cheia')
            if bt2:
                ok(bt2[0] >= 0 and bt2[1] >= 0 and bt2[2] <= w and bt2[3] <= h, f'{tag}: botão Tela cheia fora da tela na abertura {bt2}')
                for s in ['#absom', '#pular', '#dialogo .fala', '#dialogo .nome']:
                    ok(not cruza(bt2, caixa(f, s)), f'{tag}: botão Tela cheia cobre {s} na abertura')
                antes = f.evaluate('CENA&&CENA.i')
                f.click('#abtela'); pg.wait_for_timeout(500)
                ok(f.evaluate('CENA&&CENA.i') == antes, f'{tag}: tocar em Tela cheia avançou a fala')
                ok(f.evaluate('!document.fullscreenElement'), f'{tag}: segundo toque não saiu da tela cheia')
                f.click('#abtela'); pg.wait_for_timeout(500)
                ok(f.evaluate('!!document.fullscreenElement'), f'{tag}: tela cheia não abriu durante a abertura')
                pg.keyboard.press('m'); pg.wait_for_timeout(200)
                ok(f.evaluate('S.musica===false'), f'{tag}: tecla M parou de funcionar')
            pg.screenshot(path=A.captura(f'tc_abertura_{tag}.png'))
            pg.keyboard.press('Escape'); pg.wait_for_timeout(300)   # sai da tela cheia (o navegador consome o Esc)
            if f.evaluate('ABERTURA'): f.evaluate('pularCena()')
            pg.wait_for_timeout(1500)
            ok(f.locator('#abtela').count() == 0, f'{tag}: botão da abertura ficou na tela depois dela')
            ok(not errs, f'{tag}: console {errs[:3]}')
            pg.close()

        # ---------- 2. aviso de certificado ao site ----------
        def entra(f, pg):
            f.click('#abentrar'); f.wait_for_function('!!CENA', timeout=15000); pg.wait_for_timeout(300); f.evaluate('fimAbertura()'); pg.wait_for_timeout(900)
            f.click('text=ela (a estagiária)'); f.click('text=Comece a aventura'); f.wait_for_function('!!CENA', timeout=15000)
            f.evaluate("calar(); if(CENA){ clearInterval(CENA.tm); CENA=null; } document.querySelector('#dialogo').hidden=true; limpaBustos(); S.voz=false; salvar()")
        def certs(pg): return [m for m in pg.evaluate('msgs') if m.get('tipo') == 'certificado']
        def qr(f):
            d = f.evaluate("(async()=>{ const cv=await certImagem(); return cv&&cv.toDataURL('image/png'); })()")
            img = cv2.imdecode(np.frombuffer(base64.b64decode(d.split(',')[1]), np.uint8), cv2.IMREAD_COLOR)
            return cv2.QRCodeDetector().detectAndDecode(img)[0]
        def confere(f, m, niv, base):
            txt = f.evaluate("document.querySelector('#certBox,#finCert').innerText")
            ok(m['nivel'] == niv, f'certificado: nível {m["nivel"]} ≠ {niv}')
            ok(m['jogo'] == 'codigo-baoba' and m['origem'] == 'kora-edutech', f'certificado: origem/jogo errados {m}')
            ok(re.fullmatch(r'KE-[A-Z0-9]{4}-[A-Z0-9]{4}', m['codigo'] or ''), f'certificado: código fora do formato {m["codigo"]}')
            ok(m['codigo'] in txt, f'certificado: código {m["codigo"]} não aparece no certificado')
            ok(isinstance(m['horas'], int) and f'{m["horas"]} horas' in txt, f'certificado: horas {m["horas"]} não batem com o certificado')
            a, mm, d = m['data'].split('-'); ok(f'{d}/{mm}/{a}' in txt, f'certificado: data {m["data"]} não bate com o certificado')
            u = qr(f); ok(u == base + '/' + m['codigo'], f'certificado: QR leva a {u!r}, esperado {base}/{m["codigo"]}')

        for verif, kora, base, nome in [('https://teste.kora.example/verificar', 'https://outro.example/x', 'https://teste.kora.example/verificar', 'verificacaoUrl'),
                                        (None, 'https://so-kora.example/verificar/', 'https://so-kora.example/verificar', '__KORA_VERIFICA__'),
                                        (None, None, 'https://koraedutech.com.br/verificar', 'padrão')]:
            pg, f, errs = abrir(b, 390, 844, verif, kora); entra(f, pg)
            f.evaluate("for(let i=0;i<=9;i++) S.feitos[i]=true; S.cap=9; salvar(); abrirCertificado()")
            pg.wait_for_function("msgs.some(m=>m.tipo==='certificado')", timeout=15000); pg.wait_for_timeout(800)
            c = certs(pg); ok(len(c) == 1, f'[{nome}] básico: {len(c)} avisos (esperado 1)')
            confere(f, c[0], 'basico', base)
            f.evaluate('voltar()'); pg.wait_for_timeout(1800); f.evaluate('abrirCertificado()'); pg.wait_for_timeout(2500)
            ok(len(certs(pg)) == 1, f'[{nome}] reabrir o certificado repetiu o aviso')
            if nome == 'verificacaoUrl':
                ok(base.replace('https://', '') in f.evaluate("(document.querySelector('#certBox')||{}).innerText||''"), f'[{nome}] "verifique em" sem o endereço do site')
                # final da Parte 2 com 1 projeto: nível avançado, mostrado na revelação e depois na tela do certificado
                f.evaluate("for(let i=0;i<=13;i++) S.feitos[i]=true; S.port.feitos=['frete']; salvar(); const c=CAPS.findIndex(c=>c.id===14); const i=CAPS[c].passos.findIndex(x=>x.t==='final'); S.cap=c; irPasso(c,i)")
                pg.wait_for_timeout(1500)
                for _ in range(25):
                    if certs(pg)[1:] or not f.locator('#finale').count(): break
                    pg.keyboard.press('Enter'); pg.wait_for_timeout(900)
                c = certs(pg); ok(len(c) == 2 and c[1]['nivel'] == 'avancado', f'[{nome}] final: avisos {[(x["nivel"]) for x in c]}')
                if len(c) == 2:
                    txt = f.evaluate("(document.querySelector('#finCert')||{}).innerText||''")
                    ok(c[1]['codigo'] in txt, '[final] código do aviso não aparece no certificado revelado')
                for _ in range(25):
                    if not f.locator('#finale').count(): break
                    pg.keyboard.press('Enter'); pg.wait_for_timeout(700)
                f.evaluate('abrirCertificado()'); pg.wait_for_timeout(2500)
                c = certs(pg); ok(len(c) == 2, f'[{nome}] certificado depois do final repetiu o aviso ({len(c)})')
                if len(c) == 2: confere(f, c[1], 'avancado', base)
                # curso gratuito (30/11/2026): com os 3 projetos sai o Portfólio completo, sem pagamento, e o site recebe o aviso
                f.evaluate("S.feitos[14]=true; S.port.feitos=['frete','vendas','estoque']; salvar(); abrirCertificado()"); pg.wait_for_timeout(2500)
                c = certs(pg); ok(len(c) == 3 and c[2]['nivel'] == 'portfolio', f'[{nome}] portfólio: avisos {[(x["nivel"]) for x in c]}')
                if len(c) == 3:
                    confere(f, c[2], 'portfolio', base); ok(c[2]['horas'] == 50, f'[portfólio] horas {c[2]["horas"]}')
                ok(not f.locator('#bPort').count(), '[portfólio] botão de emissão ainda aparece')
            ok(not errs, f'[{nome}] console {errs[:3]}')
            pg.close()

        # sem nome na conta: o certificado não aparece, então não há aviso
        pg, f, errs = abrir(b, 390, 844, nome=''); entra(f, pg)
        f.evaluate("for(let i=0;i<=9;i++) S.feitos[i]=true; S.cap=9; salvar(); abrirCertificado()"); pg.wait_for_timeout(3000)
        ok(not certs(pg), '[sem nome] avisou certificado que não foi mostrado')
        pg.close()
        b.close()

        # WebKit (iPhone): o botão só aparece se o navegador permitir tela cheia
        b = p.webkit.launch(); pg, f, errs = abrir(b, 390, 844)
        pode = f.evaluate('podeTelaCheia()'); tem = f.locator('#abtela0').count() == 1
        ok(pode == tem, f'[WebKit] podeTelaCheia={pode} mas botão={tem}')
        if tem: f.click('#abtela0'); pg.wait_for_timeout(600); ok(not errs, f'[WebKit] console {errs[:3]}')
        print('WebKit: tela cheia disponível =', pode)
        pg.close(); b.close()
    print('\n'.join(falhas) or 'tudo certo')

if __name__ == "__main__": _main()