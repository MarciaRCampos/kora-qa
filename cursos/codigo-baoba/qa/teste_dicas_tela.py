#!/usr/bin/env python3
"""Dica com roteiro da resposta na tela, numa cópia da página /jogar do site (23/11/2026):
um exercício e uma entrega de projeto, nos 4 tamanhos. Confere que o roteiro aparece, cabe na tela e não revela a solução."""
import sys, re
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__))); import ambiente as A
from teste_telacheia_cert import abrir, TAM   # mesma cópia do site (sandbox, blob, shim)
from playwright.sync_api import sync_playwright
falhas = []; ok = lambda c, m: c or falhas.append(m)
CASOS = [('exercício', "S.okex.c12a=1; S.okex.c12b=1; irPasso(CAPS.findIndex(c=>c.id===12), CAPS.find(c=>c.id===12).passos.findIndex(p=>p.t==='codigo'))", 'A linha mais cheia'),
         ('projeto', "S.feitos={0:1,1:1,2:1,3:1,4:1,5:1,6:1,7:1,8:1,9:1,10:1,11:1}; S.port={atual:'vendas',etapa:2,codigo:'',feitos:[],entregas:{},gh:{}}; salvar(); abrirPortfolio(1)", None)]
with sync_playwright() as p:
    b = p.chromium.launch()
    for w, h in TAM:
        for nome, js, titulo in CASOS:
            tag = f'{w}x{h} {nome}'
            pg, f, errs = abrir(b, w, h)
            f.click('#abentrar'); f.wait_for_function('!!CENA', timeout=15000); f.evaluate('fimAbertura()'); pg.wait_for_timeout(800)
            f.evaluate("S.trat='ela'; S.iniciado=true; S.voz=false; salvar(); document.querySelector('#telas').innerHTML=''; TELA='cap'")
            f.evaluate(js); pg.wait_for_timeout(1200)
            if titulo: ok(f.inner_text('h2') == titulo, f'{tag}: abriu outro exercício')
            f.wait_for_selector('#edica', timeout=8000)
            f.wait_for_function("!document.querySelector('#letreiro')||getComputedStyle(document.querySelector('#letreiro')).opacity==='0'||document.querySelector('#letreiro').hidden", timeout=15000); pg.wait_for_timeout(600)
            f.click('#edica'); pg.wait_for_timeout(400)
            r = f.locator('.roteiro')
            ok(r.count() == 1, f'{tag}: roteiro não apareceu com a dica')
            if r.count():
                r.scroll_into_view_if_needed(); pg.wait_for_timeout(300)
                bx = f.evaluate("(()=>{const r=document.querySelector('.roteiro').getBoundingClientRect(); return [r.left,r.right,r.width]})()")
                ok(bx[0] >= 0 and bx[1] <= w + 1, f'{tag}: roteiro sai da tela na largura {bx}')
                ok(not f.evaluate("document.documentElement.scrollWidth>innerWidth+1"), f'{tag}: rolagem lateral')
                txt = r.inner_text(); sol = f.evaluate("(()=>{ const t=document.querySelector('h2').textContent; return (Object.values(EX).flat().concat(Object.values(PROJ).flatMap(P=>P.etapas))).find(e=>e.titulo===t).solucao })()")
                linhas = [l.strip() for l in sol.split('\n') if len(l.strip()) > 12]
                ok(not any(l in txt for l in linhas), f'{tag}: o roteiro mostra uma linha da solução')
                fs = f.evaluate("parseFloat(getComputedStyle(document.querySelector('.roteiro li')).fontSize)")
                ok(fs >= 14, f'{tag}: letra do roteiro pequena ({fs}px)')
                pg.screenshot(path=A.captura(f'dica_{w}x{h}_{nome}.png'))
            ok(not errs, f'{tag}: console {errs[:3]}')
            pg.close()
    b.close()
print('\n'.join(falhas) or 'tudo certo')
