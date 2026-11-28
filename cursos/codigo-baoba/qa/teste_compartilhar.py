#!/usr/bin/env python3
"""Compartilhamentos, vídeos do final e certificado, dentro de uma cópia da página /jogar/baoba do site
(iframe blob isolado com o sandbox atual do site, storage-shim, nome da conta e arquivosBase).
Confere de verdade: arquivos baixados (PNG 1080×1920 do Story, PNG 1080×1350 e PDF do certificado), texto copiado
(lido da área de transferência), janelas do LinkedIn, abertura de outro curso na janela principal, vídeo certo para
a orientação da tela e o desafio entre amigos (código → modo relâmpago do amigo).
Uso: KORA_JOGO=<index.html> python3 qa/teste_compartilhar.py [outro.html] [--webkit]"""
import json, sys, io
from PIL import Image
from playwright.sync_api import sync_playwright
import ambiente as A   # jogo (KORA_JOGO), servidor local e pasta de saída
arq = next((a for a in sys.argv[1:] if a.endswith('.html')), str(A.JOGO))
html = open(arq, encoding='utf-8').read()
BASE = A.BASE
SANDBOX = 'allow-scripts allow-forms allow-popups allow-modals allow-downloads allow-popups-to-escape-sandbox allow-top-navigation-by-user-activation'
falhas = []; ok = lambda c, m: c or falhas.append(m)

def host(estado):
    ini = json.dumps({'mg_codigo_baoba_v3': json.dumps(estado), 'mg_codigo_baoba_abertura_v1': '1'})
    shim = ("<script>window.__MESTRES_GRIOTS__={completo:true,nome:'Ana Souza Lima',arquivosBase:'%s',videosBase:'%svideos/'};(function(){var m=%s;var s={getItem:k=>k in m?m[k]:null,setItem:(k,v)=>{m[k]=String(v)},removeItem:k=>{delete m[k]},clear:()=>{m={}},key:i=>Object.keys(m)[i]||null,get length(){return Object.keys(m).length}};Object.defineProperty(window,'localStorage',{configurable:true,get:()=>s});})();</script>" % (BASE, BASE, ini))
    jogo = html.replace('<head>', '<head>' + shim, 1)
    return """<!doctype html><html><body style="margin:0"><script>
window.msgs=[]; addEventListener('message',e=>{ if(e.data&&(e.data.origem||e.data.acao)) msgs.push(e.data); });
const b=new Blob([%s],{type:'text/html'}); const f=document.createElement('iframe'); f.id='jogo';
f.sandbox='%s'; f.style='width:100vw;height:100vh;border:0'; f.src=URL.createObjectURL(b); document.body.appendChild(f);
</script></body></html>""" % (json.dumps(jogo).replace('</', '<\\/'), SANDBOX)

def estado(projetos):
    return {'nome': 'Ana', 'trat': 'ela', 'cap': 14, 'passo': 0, 'feitos': {str(i): True for i in range(15)}, 'est': {}, 'buzios': [], 'progs': {}, 'codigos': {}, 'okex': {},
            'port': {'atual': None, 'etapa': 0, 'codigo': '', 'feitos': projetos, 'entregas': {}, 'gh': {}}, 'prova': {}, 'musica': False, 'vol': .6, 'voz': False,
            'blips': False, 'vel': 2, 'iniciado': True, 'pontos': 300}

def img_tam(d): return Image.open(io.BytesIO(open(d.path(), 'rb').read())).size

navs = ['chromium', 'webkit'] if '--webkit' in sys.argv else ['chromium']
with sync_playwright() as p:
    for nav in navs:
        for W, H in [(390, 844), (1366, 768)]:
            tag = f'{nav} {W}x{H}'
            b = getattr(p, nav).launch(**({'args': ['--autoplay-policy=no-user-gesture-required']} if nav == 'chromium' else {}))
            ctx = b.new_context(viewport={'width': W, 'height': H}, accept_downloads=True, **({'permissions': ['clipboard-read', 'clipboard-write']} if nav == 'chromium' else {}))
            pedidos = []; pops = []
            ctx.route('**/*', lambda r: (pedidos.append(r.request.url), r.abort()) if any(h in r.request.url for h in ['koraedutech.com.br', 'linkedin.com']) else r.continue_())
            ctx.on('page', lambda np: pops.append(np))
            def nova(projetos=['frete']):
                pg = ctx.new_page(); errs = []; dls = []
                pg.on('console', lambda m: m.type == 'error' and 'net::ERR' not in m.text and 'Failed to load resource' not in m.text and errs.append(m.text[:150]))
                pg.on('pageerror', lambda e: errs.append(str(e)[:150])); pg.on('download', lambda d: dls.append(d))
                pg.goto(A.pagina('_site_share.html', host(estado(projetos)))); pg.wait_for_timeout(2200)
                f = [x for x in pg.frames if x != pg.main_frame][0]
                f.wait_for_function("typeof S!=='undefined'", timeout=20000)
                pg.locator('#jogo').focus(); f.evaluate("window.focus()")
                return pg, f, errs, dls
            def cola(pg):
                if nav != 'chromium': return None
                try: return pg.evaluate("navigator.clipboard.readText()")
                except Exception: return None

            # ---------- final da Parte 2: vídeo, placar, certificado, compartilhar, próxima missão ----------
            pg, f, errs, dls = nova()
            f.evaluate("abrirMapa(); TELA='cap'; S.cap=14; renderFinal({parte:2})"); pg.wait_for_timeout(1500)
            v = f.evaluate("(()=>{ const v=document.querySelector('#finVid'); return v?{src:v.currentSrc||v.querySelector('source').src, rs:v.readyState, t:v.currentTime, poster:v.poster}:null })()")
            vert = H > W * 1.1
            if v:
                ok(v['src'].endswith('final-baoba-v.mp4' if vert else 'final-baoba.mp4'), f'[{tag}] vídeo errado para a tela: {v["src"]}')
                ok(v['rs'] >= 2 or v['t'] > 0, f'[{tag}] o vídeo não começou: {v}')
            else: falhas.append(f'[{tag}] o final não mostrou o vídeo')
            for _ in range(6):
                if f.evaluate("!!document.querySelector('#finStory')"): break
                pg.keyboard.press('Enter'); pg.wait_for_timeout(1200)
            ok(f.evaluate("!!document.querySelector('#finStory')"), f'[{tag}] não chegou à etapa de compartilhar')
            for _ in range(20):
                if f.evaluate("(()=>{ const i=document.querySelector('#finStory'); return !!(i&&i.naturalWidth) })()"): break
                pg.wait_for_timeout(300)
            st = f.evaluate("(()=>{ const i=document.querySelector('#finStory'); return i?[i.naturalWidth,i.naturalHeight]:null })()")
            ok(st == [1080, 1920], f'[{tag}] imagem do Story com tamanho {st}')
            n0 = len(dls); f.click('#finBaixar'); pg.wait_for_timeout(2000)
            ok(len(dls) > n0 and img_tam(dls[-1]) == (1080, 1920), f'[{tag}] Baixe a imagem não baixou o Story 1080×1920')
            f.click('#finCopiar'); pg.wait_for_timeout(600); t = cola(pg)
            if nav == 'chromium': ok(t and '@koraedutech' in t and 'Código Baobá' in t, f'[{tag}] Copie o texto não copiou: {t!r}')
            ok('copiado' in f.inner_text('#finMsg').lower(), f'[{tag}] sem aviso de texto copiado: {f.inner_text("#finMsg")!r}')
            p0 = len(pops); q0 = len(pedidos); f.click('#finLinked'); pg.wait_for_timeout(1200)
            ok(any('linkedin.com/sharing/share-offsite' in u for u in pedidos[q0:]) or len(pops) > p0, f'[{tag}] LinkedIn não abriu')
            n0 = len(dls); f.click('#finCompart'); pg.wait_for_timeout(2500)
            ok(len(dls) > n0 or 'compart' in f.inner_text('#finMsg').lower() or 'salva' in f.inner_text('#finMsg').lower(), f'[{tag}] Compartilhe não fez nada: {f.inner_text("#finMsg")!r}')
            for _ in range(4):
                if f.evaluate("!!document.querySelector('.fin-curso')"): break
                pg.keyboard.press('Enter'); pg.wait_for_timeout(1000)
            cursos = f.evaluate("[...document.querySelectorAll('.fin-curso b')].map(b=>b.textContent)")
            ok(cursos == ['Operação QueryZero', 'Missão Commit'], f'[{tag}] próxima missão da Parte 2: {cursos}')
            q0 = len(pedidos); f.click('.fin-curso >> nth=0'); pg.wait_for_timeout(1500)
            foi = [u for u in pedidos[q0:] if 'koraedutech.com.br/jogar/queryzero' in u]
            ok(foi, f'[{tag}] "Comece este curso" não abriu o QueryZero no site')
            ok(pg.url.startswith('https://koraedutech.com.br') or not pg.url.startswith(BASE) or any(m.get('tipo') == 'abrir' for m in (pg.evaluate('msgs') if pg.url.startswith(BASE) else [])), f'[{tag}] não abriu na janela principal')
            ok(not errs, f'[{tag}] erros no final: {errs[:3]}')
            pg.close()

            # ---------- final da Parte 1: próxima missão ----------
            pg, f, errs, dls = nova([])
            f.evaluate("abrirMapa(); TELA='cap'; S.cap=9; renderFinal({parte:1})"); pg.wait_for_timeout(800)
            for _ in range(8):
                if f.evaluate("!!document.querySelector('.fin-curso')"): break
                pg.keyboard.press('Enter'); pg.wait_for_timeout(1100)
            cursos = f.evaluate("[...document.querySelectorAll('.fin-curso b')].map(b=>b.textContent)")
            ok(cursos == ['Código Baobá · Parte 2', 'Missão Commit'], f'[{tag}] próxima missão da Parte 1: {cursos}')
            f.click('.fin-curso >> nth=0'); pg.wait_for_timeout(1500)
            ok(f.evaluate("TELA==='cap'&&S.cap===10"), f'[{tag}] "Comece a Parte 2" não abriu o capítulo 10')
            ok(not errs, f'[{tag}] erros no final da Parte 1: {errs[:3]}')
            pg.close()

            # ---------- desafio entre amigos ----------
            pg, f, errs, dls = nova()
            f.evaluate("abrirMapa(); abrirRelampago()"); pg.wait_for_timeout(500); f.click('#rlok'); pg.wait_for_timeout(500)
            for _ in range(3):
                r = f.evaluate("RL && RL.banco[RL.i] ? RL.banco[RL.i].r : -1")   # alternativas sorteadas: clica pelo índice original
                bt = f.locator(f'#painel .op[data-k="{r}"]')
                if bt.count(): bt.click(); pg.wait_for_timeout(700)
            f.evaluate("fimRelampago()"); pg.wait_for_timeout(600)
            cod = f.inner_text('#rlcod').strip()
            ok(cod.startswith('BAOBA-'), f'[{tag}] código de desafio estranho: {cod[:30]}')
            f.click('#rlcopia'); pg.wait_for_timeout(500); t = cola(pg)
            if nav == 'chromium': ok(t == cod, f'[{tag}] Copie o código não copiou o código')
            f.click('#rllink'); pg.wait_for_timeout(500); t = cola(pg)
            if nav == 'chromium':
                ok(t and 'koraedutech.com.br/jogar/baoba?desafio=' + cod in t and 'Código de desafio' in t, f'[{tag}] convite do desafio errado: {t!r}')
                ok(t and 'github.io' not in t, f'[{tag}] convite ainda aponta para o GitHub')
            f.evaluate("abrirMapa()"); pg.wait_for_timeout(500)
            f.click('text=Código de desafio'); pg.wait_for_timeout(400)
            f.fill('#dcod', cod); f.click('#dok'); pg.wait_for_timeout(700)
            ok('Desafio de Ana' in f.inner_text('#painel'), f'[{tag}] o código não abriu o desafio: {f.inner_text("#painel")[:80]!r}')
            ok(not errs, f'[{tag}] erros no desafio: {errs[:3]}')
            pg.close()

            # ---------- certificado: botões ----------
            pg, f, errs, dls = nova()
            f.evaluate("abrirMapa(); abrirCertificado()"); pg.wait_for_timeout(2500)
            n0 = len(dls); f.click('#bImg'); pg.wait_for_timeout(5000)
            ok(len(dls) > n0 and img_tam(dls[-1]) == (1080, 1350), f'[{tag}] Baixe a imagem do certificado falhou')
            n0 = len(dls); f.click('#bPdf'); pg.wait_for_timeout(6000)
            ok(len(dls) > n0 and open(dls[-1].path(), 'rb').read(5) == b'%PDF-', f'[{tag}] Baixe o PDF falhou')
            n0 = len(dls); f.click('#bShare'); pg.wait_for_timeout(5000)
            ok(len(dls) > n0, f'[{tag}] Compartilhe (certificado) não salvou a imagem')
            q0 = len(pedidos); p0 = len(pops); f.click('#bLink'); pg.wait_for_timeout(1200)
            lk = [u for u in pedidos[q0:] if 'linkedin.com/profile/add' in u]
            ok(lk and 'organizationName=Kora+EduTech' in lk[0] and 'certUrl=https%3A%2F%2Fkoraedutech.com.br%2Fverificar%2FKE-' in lk[0], f'[{tag}] Adicione ao LinkedIn: {lk[:1]}')
            f.click('#bCopy'); pg.wait_for_timeout(500); t = cola(pg)
            if nav == 'chromium': ok(t and t.startswith('KE-') and 'koraedutech.com.br/verificar/KE-' in t, f'[{tag}] Copie o código: {t!r}')
            ok(not errs, f'[{tag}] erros no certificado: {errs[:3]}')
            pg.close(); b.close()
            print(tag, 'ok' if not [x for x in falhas if tag in x] else 'com falhas')
print('\n'.join(falhas) or 'tudo certo')
