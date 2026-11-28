#!/usr/bin/env python3
"""Projeto Vendas aberto no fim da Parte 1, Base rápida só para quem não fez os caps 10 e 11, falas condicionais do cap 14."""
import sys
from playwright.sync_api import sync_playwright
import ambiente as A   # jogo (KORA_JOGO), servidor local e pasta de saída
URL=sys.argv[1] if len(sys.argv)>1 else A.URL
falhas=[]; ok=lambda c,m: c or falhas.append(m)
with sync_playwright() as p:
  b=p.chromium.launch()
  for w,h in [(1366,768),(390,844),(844,390),(740,360)]:
    tag=f'{w}x{h}'; pg=b.new_page(viewport={'width':w,'height':h}); errs=[]
    pg.on('pageerror',lambda e: errs.append(str(e))); pg.on('console',lambda m: m.type=='error' and errs.append(m.text))
    pg.goto(URL); pg.wait_for_timeout(800)
    pg.evaluate("localStorage.setItem(ABERTURA_CHAVE,'1')"); pg.reload(); pg.wait_for_timeout(800)
    pg.click('text=ela (a estagiária)'); pg.click('text=Comece a aventura'); pg.wait_for_function('!!CENA',timeout=15000); pg.wait_for_timeout(300)
    pg.evaluate("calar(); if(CENA){ clearInterval(CENA.tm); CENA=null; } document.querySelector('#dialogo').hidden=true; limpaBustos(); S.voz=false; for(let i=0;i<=9;i++) S.feitos[i]=true; S.cap=9; salvar(); abrirPortfolio(1);")
    pg.wait_for_timeout(900)
    dis=pg.evaluate("[...document.querySelectorAll('.projeto')].map(x=>x.dataset.k+':'+x.disabled)")
    ok(all(x.endswith('false') for x in dis), f'{tag}: projetos trancados no fim da Parte 1 {dis}')
    pg.screenshot(path=A.captura(f'{tag}_projetos.png'))
    pg.click('.projeto[data-k="vendas"]'); pg.wait_for_timeout(900)
    txt=pg.inner_text('#painel'); ok('Base rápida: textos e dicionários' in txt, f'{tag}: Base rápida não apareceu')
    ok(not pg.evaluate("document.documentElement.scrollWidth>innerWidth+1"), f'{tag}: rolagem lateral na Base rápida')
    pg.screenshot(path=A.captura(f'{tag}_base.png'), full_page=False)
    pos=pg.evaluate("[...document.querySelectorAll('#painel .op')].findIndex(b=>+b.dataset.k===BASES.dic.pergunta.r)+1")  # alternativas sorteadas
    pg.keyboard.press(str(pos)); pg.wait_for_timeout(400)
    ok('Isso!' in pg.inner_text('#bmsg'), f'{tag}: tecla {pos} (alternativa certa) não respondeu certo na Base rápida')
    pg.click('#bsegue'); pg.wait_for_timeout(1200)
    ok('Etapa 1' in pg.inner_text('#painel') and pg.is_visible('#verbase'), f'{tag}: etapa 1 do Vendas não abriu depois da Base rápida')
    pg.click('#verbase'); pg.wait_for_timeout(700); ok('Base rápida' in pg.inner_text('#painel'), f'{tag}: botão Base rápida não reabriu')
    pg.click('#bsegue'); pg.wait_for_timeout(900)
    pg.click('#trocaproj'); pg.wait_for_timeout(700); pg.click('.projeto[data-k="vendas"]'); pg.wait_for_timeout(900)
    ok('Etapa 1' in pg.inner_text('#painel'), f'{tag}: Base rápida apareceu de novo para quem já viu')
    # quem fez os caps 10 e 11 não vê a Base rápida
    pg.evaluate("S.port.baseVista={}; S.feitos[10]=true; S.feitos[11]=true; S.port.atual=null; salvar(); renderPortfolio();"); pg.wait_for_timeout(600)
    pg.click('.projeto[data-k="vendas"]'); pg.wait_for_timeout(900)
    ok('Base rápida: textos' not in pg.inner_text('#painel'), f'{tag}: Base rápida apareceu para quem fez a Parte 2')
    # falas do cap 14 conforme os projetos feitos
    fala=lambda: pg.evaluate("(()=>{ const c=CAPS.find(c=>c.id===14); const p=c.passos.find(x=>x.t==='cena'&&x.falas.some(f=>f[2]&&f[2].se)); return p.falas.filter(f=>!(f[2]&&f[2].se)||COND[f[2].se]()).map(f=>f[0]+':'+f[1].slice(0,70)); })()")
    pg.evaluate("S.port.feitos=[]"); a=fala()
    pg.evaluate("S.port.feitos=['vendas']"); b2=fala()
    pg.evaluate("S.port.feitos=['vendas','frete','estoque']"); c=fala()
    ok(len(a)==2 and 'Separei um projeto' in a[1], f'{tag}: falas sem Vendas {a}')
    ok(len(b2)==2 and 'completar' in b2[1], f'{tag}: falas com Vendas {b2}')
    ok(len(c)==2 and 'três projetos' in c[1], f'{tag}: falas com 3 projetos {c}')
    ok(not errs, f'{tag}: console {errs[:3]}')
    pg.close()
  b.close()
print('\n'.join(falhas) or 'tudo certo')
