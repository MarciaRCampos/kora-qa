#!/usr/bin/env python3
"""Aulas guiadas na cópia da página /jogar do site, nos 4 tamanhos: percorre todos os quadros (26/11/2026).
Confere: "Continuar" só no último quadro; Anterior e Próximo inteiros na tela; linha destacada visível dentro do painel;
pausa "Antes de rodar, pense" segura o avanço; sem rolagem lateral; teclado (→ ← Enter); no fim vem o "Resumo para consultar"."""
import sys; sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__))); import ambiente as A
from teste_telacheia_cert import abrir, TAM
from playwright.sync_api import sync_playwright
falhas = []; ok = lambda c, m: c or falhas.append(m)
ROSTO = "(()=>{const a=document.querySelector('#gAv').getBoundingClientRect(), p=document.querySelector('#painel').getBoundingClientRect(); return a.top>=p.top-1 && a.bottom<=p.bottom})()"
def dentro(f, sel, w, h):
    b = f.evaluate(f"(()=>{{const e=document.querySelector('{sel}'); if(!e||e.offsetParent===null) return null; const r=e.getBoundingClientRect(); return [r.left,r.top,r.right,r.bottom]}})()")
    return b is not None and b[0] >= -1 and b[2] <= w + 1 and b[1] >= -1 and b[3] <= h + 1
with sync_playwright() as p:
    b = p.chromium.launch()
    pg, f, errs = abrir(b, 390, 844)
    caps = f.evaluate("CAPS.map((c,i)=>[i, c.passos.findIndex(p=>p.t==='guia')]).filter(x=>x[1]>=0)"); pg.close()
    so = [int(x) for x in sys.argv[1:] if x.isdigit()]   # ex.: python3 qa/teste_guia_tela.py 7  (só o capítulo 7)
    if so: caps = [c for c in caps if c[0] in so]
    for w, h in TAM:
        for ci, pi in caps:
            tag = f'{w}x{h} cap {ci}'
            pg, f, errs = abrir(b, w, h)
            f.evaluate("S.trat='ela'; S.iniciado=true; S.voz=false; salvar(); document.querySelector('#telas').innerHTML=''; TELA='cap'")
            f.evaluate(f"irPasso({ci},{pi})"); f.wait_for_selector('#painel .guia', timeout=15000)
            f.wait_for_function("!document.querySelector('#letreiro')", timeout=15000); pg.wait_for_timeout(400)
            n = f.evaluate("GU.p.quadros.length")
            for i in range(n):
                q = f.evaluate("({i:GU.i, prever:!!GU.p.quadros[GU.i].prever, hl:(GU.p.quadros[GU.i].hl||[]).length})")
                ok(q['i'] == i, f'{tag}: esperava o quadro {i+1}, está no {q["i"]+1}')
                ult = i == n - 1
                txt = f.inner_text('#gProx')
                ok(('Continuar' in txt) == ult, f'{tag} q{i+1}: botão "{txt}" (Continuar só no último)')
                ok(dentro(f, '#gAnt', w, h) or f.evaluate("document.querySelector('#painel').scrollHeight>document.querySelector('#painel').clientHeight"), f'{tag} q{i+1}: Anterior fora da tela')
                f.locator('#gProx').scroll_into_view_if_needed()
                ok(dentro(f, '#gProx', w, h) and dentro(f, '#gAnt', w, h), f'{tag} q{i+1}: Anterior/Próximo cortados')
                ok(not f.evaluate("document.documentElement.scrollWidth>innerWidth+1 || [...document.querySelectorAll('#painel .guia *')].some(e=>e.getBoundingClientRect().right>innerWidth+1)"), f'{tag} q{i+1}: rolagem lateral ou algo saindo pela direita')
                ok(f.evaluate(ROSTO), f'{tag} q{i+1}: rosto de quem fala cortado')
                if q['hl']:
                    vis = f.evaluate("(()=>{const a=document.querySelector('#gPre .hl'), r=a.getBoundingClientRect(); return ['#gPre','#painel .g-painel','#painel'].every(s=>{const p=document.querySelector(s).getBoundingClientRect(); return r.top>=p.top-2 && r.bottom<=p.bottom+2}) || ['#gPre','#painel .g-painel'].every(s=>{const p=document.querySelector(s).getBoundingClientRect(); return r.top>=p.top-2 && r.bottom<=p.bottom+2}) && getComputedStyle(document.querySelector('#painel .g-painel')).overflowY!=='visible'})()")
                    ok(vis, f'{tag} q{i+1}: linha destacada fora da área visível do painel')
                if i in (0, n // 2, n - 1) or q['prever']:
                    pg.screenshot(path=A.captura(f'guia_{w}x{h}_c{ci}_q{i+1}.png'))
                if ult: break
                if q['prever']:
                    f.click('#gProx'); pg.wait_for_timeout(150)          # completa o texto (se ainda digitando) ou revela
                    if not f.evaluate("GU.revelou"): f.click('#gProx'); pg.wait_for_timeout(250)
                    ok(f.evaluate("GU.i") == i and f.is_visible('#gPrevTxt'), f'{tag} q{i+1}: a pausa para pensar foi pulada')
                    pg.wait_for_timeout(200)
                    ok(f.evaluate(ROSTO), f'{tag} q{i+1}: depois de revelar a resposta, o rosto de quem fala ficou cortado')
                    if f.evaluate("!document.querySelector('#gTerm').hidden"): pg.screenshot(path=A.captura(f'guia_{w}x{h}_c{ci}_q{i+1}_resposta.png'))
                if i % 2: pg.keyboard.press('ArrowRight')
                else: f.click('#gProx')
                pg.wait_for_timeout(120)
                if f.evaluate("GU.i") == i: (pg.keyboard.press('Enter') if i % 3 else f.click('#gProx')); pg.wait_for_timeout(200)
            # volta um com ←, depois vai até o fim e continua
            pg.keyboard.press('ArrowLeft'); pg.wait_for_timeout(150); ok(f.evaluate("GU.i") == n - 2, f'{tag}: ← não voltou')
            for _ in range(8):
                if not f.evaluate("!!document.querySelector('#painel .guia')"): break
                f.click('#gProx'); pg.wait_for_timeout(250)
            pg.wait_for_timeout(300)
            if f.evaluate(f"CAPS[{ci}].passos[{pi}+1].t") == 'aula':   # no cap 8 a aula guiada vem antes do interrogatório
                ok('resumo para consultar' in f.inner_text('#painel').lower(), f'{tag}: depois da aula guiada não veio o "Resumo para consultar"')
            ok(f.evaluate("S.passo") == pi + 1, f'{tag}: passo salvo {f.evaluate("S.passo")}, esperado {pi+1}')
            ok(not errs, f'{tag}: console {errs[:3]}')
            pg.close()
    b.close()
print('\n'.join(falhas) or 'tudo certo')
