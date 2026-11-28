#!/usr/bin/env python3
"""Teste geral do Código Baobá nos 4 tamanhos: abertura, cadastro, mapa e cadeados, prova rápida,
progresso salvo, aula narrada, exercício, quiz pelo teclado, entrevista simulada, final. Uso:
    python3 qa/teste_geral.py [URL]"""
import sys, time
from playwright.sync_api import sync_playwright
import ambiente as A   # jogo (KORA_JOGO), servidor local e pasta de saída
URL = sys.argv[1] if len(sys.argv) > 1 else A.URL
VPS = [(1366,768),(390,844),(844,390),(740,360)]
OUT = str(A.CAPTURAS)
falhas = []
def ok(cond, msg):
    if not cond: falhas.append(msg)
with sync_playwright() as p:
  b = p.chromium.launch()
  for w,h in VPS:
    tag=f'{w}x{h}'; pg=b.new_page(viewport={'width':w,'height':h}); errs=[]
    pg.on('pageerror',lambda e: errs.append(str(e))); pg.on('console',lambda m: m.type=='error' and errs.append(m.text))
    hs=lambda nome: (pg.evaluate("document.documentElement.scrollWidth>innerWidth+1") and falhas.append(f'{tag} {nome}: rolagem lateral'), pg.screenshot(path=f'{OUT}/{tag}_{nome}.png'))
    pg.goto(URL); pg.wait_for_timeout(1000)
    ok(pg.is_visible('#abentrar'), f'{tag}: portão da abertura não apareceu'); hs('portao')
    pg.click('#abentrar'); pg.wait_for_timeout(1500); hs('abertura')
    if w in (1366,390):
      t=time.time()
      while pg.evaluate('ABERTURA') and time.time()-t<80: pg.wait_for_timeout(500)
      ok(not pg.evaluate('ABERTURA'), f'{tag}: abertura não terminou sozinha')
    else:
      pg.keyboard.press('Escape'); pg.wait_for_timeout(800)
    pg.wait_for_timeout(600)
    ok(pg.is_visible('text=Rever a abertura'), f'{tag}: botão Rever a abertura não está visível'); hs('inicio')
    pg.click('text=ela (a estagiária)'); pg.click('text=Comece a aventura')
    pg.wait_for_function('!!CENA',timeout=15000); pg.wait_for_timeout(1200); hs('cena')
    pg.evaluate("pularCena()"); pg.wait_for_timeout(1500)
    # mapa e cadeados
    pg.evaluate("abrirMapa()"); pg.wait_for_timeout(900); hs('mapa')
    tr=pg.evaluate("[...document.querySelectorAll('.no-mapa')].map(n=>n.classList.contains('trancado'))")
    ok(tr[1]==False and all(tr[2:]), f'{tag}: cadeados errados no mapa {tr[:4]}')
    # prova rápida do cap 1 (acertando tudo)
    pg.evaluate("iniciarCap(1)"); pg.wait_for_timeout(3600)
    ok(pg.is_visible('#pvfazer'), f'{tag}: prova rápida não apareceu'); hs('prova')
    pg.click('#pvfazer'); pg.wait_for_timeout(500)
    for q in range(5):
      r=pg.evaluate(f"PROVAS[1][{q}].r"); pos=pg.evaluate("r=>[...document.querySelectorAll('#painel .op')].findIndex(b=>+b.dataset.k===r)+1", r); pg.keyboard.press(str(pos))  # alternativas sorteadas: tecla = posição do índice original; pg.wait_for_timeout(500)
      pg.keyboard.press('Enter'); pg.wait_for_timeout(500)
    pg.wait_for_timeout(800)
    ok(pg.evaluate("!!S.feitos[1]"), f'{tag}: prova rápida com 5 acertos não concluiu o capítulo'); hs('prova_fim')
    # progresso salvo
    pg.reload(); pg.wait_for_timeout(1500)
    ok(pg.evaluate("!!S.iniciado && !!S.feitos[1]"), f'{tag}: progresso não voltou depois de recarregar')
    pg.evaluate("abrirMapa()"); pg.wait_for_timeout(700)
    tr=pg.evaluate("[...document.querySelectorAll('.no-mapa')].map(n=>n.classList.contains('trancado'))")
    ok(tr[2]==False and tr[3]==True, f'{tag}: cap 2 não abriu depois da prova {tr[:4]}')
    # Esc volta
    pg.keyboard.press('Escape'); pg.wait_for_timeout(700)
    ok(pg.evaluate("TELA")=='inicio', f'{tag}: Esc no mapa não voltou ao início ({pg.evaluate("TELA")})')
    pg.click('text=Continuar a jornada'); pg.wait_for_timeout(1200)
    ok(pg.evaluate('TELA')!='inicio', f'{tag}: Continuar a jornada não saiu da tela inicial')
    # aula narrada
    ir=lambda cap,t: pg.evaluate(f"(()=>{{const c=CAPS.findIndex(c=>c.id==={cap}); const i=CAPS[c].passos.findIndex(x=>x.t==='{t}'); S.cap=c; irPasso(c,i);}})()")
    ir(2,'aula'); pg.wait_for_timeout(1200)
    ok(pg.is_visible('.ouvir-aula'), f'{tag}: aula sem botão da Nina'); hs('aula')
    ir(2,'codigo'); pg.wait_for_timeout(1500); hs('codigo')
    ok(pg.evaluate("!!document.querySelector('#painel textarea, #painel .cm, #painel [contenteditable]')"), f'{tag}: exercício sem editor')
    ir(9,'quiz'); pg.wait_for_timeout(1000); hs('entrevista')
    ok('Esta entrevista é uma simulação' in pg.inner_text('#painel'), f'{tag}: aviso da entrevista simulada ausente')
    ir(9,'final'); pg.wait_for_timeout(1500); hs('final')
    ok(not errs, f'{tag}: erros no console {errs[:3]}')
    pg.close()
  b.close()
print('\n'.join(falhas) if falhas else 'tudo certo nos 4 tamanhos')
sys.exit(1 if falhas else 0)
