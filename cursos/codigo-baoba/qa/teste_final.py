#!/usr/bin/env python3
"""Som (abertura e final), reduzir movimento e final do curso (próxima missão com postMessage 'abrir', aviso de marcação,
chamadas no imperativo), nos 4 tamanhos, dentro do quadro isolado que simula o site."""
import json, sys
from playwright.sync_api import sync_playwright
import ambiente as A   # jogo (KORA_JOGO), servidor local e pasta de saída
BASE=A.BASE
html=A.html()
falhas=[]; ok=lambda c,m: c or falhas.append(m)
obj=json.dumps({'nome':'Ana Souza','arquivosBase':BASE,'videosBase':BASE+'videos/','completo':True})
shim="<script>window.__MESTRES_GRIOTS__="+obj+";(function(){var m={};var s={getItem:k=>k in m?m[k]:null,setItem:(k,v)=>{m[k]=String(v)},removeItem:k=>{delete m[k]},clear:()=>{m={}},key:i=>Object.keys(m)[i]||null,get length(){return Object.keys(m).length}};Object.defineProperty(window,'localStorage',{value:s,configurable:true});})();</script>"
jogo=html.replace('<head>','<head>'+shim,1)
pag="""<!doctype html><html><body style="margin:0"><script>
window.msgs=[]; addEventListener('message',e=>{ if(e.data&&e.data.origem) msgs.push(e.data); });
const b=new Blob([%s],{type:'text/html'}); const f=document.createElement('iframe'); f.id='jogo';
f.sandbox='allow-scripts allow-forms allow-popups allow-modals allow-downloads allow-popups-to-escape-sandbox allow-top-navigation-by-user-activation'; f.style='width:100vw;height:100vh;border:0'; f.src=URL.createObjectURL(b); document.body.appendChild(f);
</script></body></html>""" % json.dumps(jogo).replace("</","<\\/")
PAG=A.pagina('_site_final.html',pag)
with sync_playwright() as p:
  b=p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
  for w,h in [(1366,768),(390,844),(844,390),(740,360)]:
    tag=f'{w}x{h}'; ctx=b.new_context(viewport={'width':w,'height':h}); popups=[]; pedidos=[]; ctx.on('page',lambda pp: popups.append(pp)); ctx.on('request',lambda r: pedidos.append(r.url)); ctx.route('**/*', lambda r: r.abort() if 'koraedutech.com.br' in r.request.url or 'linkedin.com' in r.request.url else r.continue_()); pg=ctx.new_page(); errs=[]
    pg.on('console',lambda m: m.type=='error' and errs.append(m.text)); pg.on('pageerror',lambda e: errs.append(str(e)))
    pg.goto(PAG); pg.wait_for_selector('#jogo'); pg.wait_for_timeout(2000)
    f=[x for x in pg.frames if x!=pg.main_frame][0]; f.wait_for_selector('#abentrar',timeout=20000)
    # som na abertura: desliga música, vozes e bipes
    f.click('#abentrar'); pg.wait_for_timeout(2500)
    tocava=f.evaluate("!!(CLIP&&!CLIP.paused)")
    pg.keyboard.press('m'); pg.wait_for_timeout(500)
    st=f.evaluate("({m:S.musica,v:S.voz,b:S.blips,clip:!!(CLIP&&!CLIP.paused)})")
    ok(st=={'m':False,'v':False,'b':False,'clip':False}, f'{tag}: tecla M na abertura não desligou tudo {st} (voz tocava: {tocava})')
    pg.keyboard.press('m'); pg.wait_for_timeout(300)
    ok(f.evaluate("S.musica&&S.voz"), f'{tag}: tecla M não religou o som')
    pg.keyboard.press('Escape'); pg.wait_for_timeout(1200)
    # reduzir movimento nos Ajustes
    f.evaluate("abrirAjustes()"); pg.wait_for_timeout(500)
    btn=f.locator('button[aria-label="Reduzir movimento"]'); ok(btn.count()==1, f'{tag}: sem opção Reduzir movimento')
    btn.click(); pg.wait_for_timeout(300)
    ok(f.evaluate("REDUZ && document.documentElement.classList.contains('reduz') && S.reduz===true"), f'{tag}: Reduzir movimento não ligou')
    btn.click(); pg.wait_for_timeout(300)
    ok(f.evaluate("!REDUZ && !document.documentElement.classList.contains('reduz')"), f'{tag}: Reduzir movimento não desligou')
    f.evaluate("fecharModal()")
    # final da Parte 2
    f.click('text=ela (a estagiária)'); f.click('text=Comece a aventura'); f.wait_for_function('!!CENA',timeout=15000); pg.wait_for_timeout(400)
    f.evaluate("calar(); if(CENA){ clearInterval(CENA.tm); CENA=null; } document.querySelector('#dialogo').hidden=true; limpaBustos(); S.voz=false; for(let i=0;i<=13;i++) S.feitos[i]=true; S.port.feitos=['frete']; salvar(); const c=CAPS.findIndex(c=>c.id===14); const i=CAPS[c].passos.findIndex(x=>x.t==='final'); S.cap=c; irPasso(c,i)")
    pg.wait_for_timeout(1500)
    etapas=[]
    for _ in range(25):
      if not f.locator('#finale').count(): break
      etapas.append(f.evaluate("(document.querySelector('#finPalco')||{}).innerText||''")[:40])
      pg.keyboard.press('Enter'); pg.wait_for_timeout(900)
    ok(not f.locator('#finale').count(), f'{tag}: a animação do final não terminou com Enter')
    pg.wait_for_timeout(1200)
    txt=f.inner_text('#painel')
    ok('Marque a @koraedutech quando postar!' in txt, f'{tag}: sem aviso de marcação')
    ok('reposta' not in txt, f'{tag}: ainda promete repostar')
    ok('Comece este curso' in txt and 'Compartilhe' in txt, f'{tag}: chamadas não estão no imperativo')
    ok(not f.evaluate("document.documentElement.scrollWidth>innerWidth+1"), f'{tag}: rolagem lateral no final')
    pg.screenshot(path=A.captura(f'final_{tag}.png'))
    tipos={m.get('tipo') for m in pg.evaluate("msgs")}
    ok('concluido' in tipos, f'{tag}: site não recebeu tipo concluido {tipos}')
    # "Comece este curso": com o sandbox atual do site, o jogo abre o curso na janela principal (num toque)
    q0=len(pedidos); p0=len(popups)
    f.locator('.fin-curso').first.click()
    def abriu():
        return any('koraedutech.com.br/jogar/' in u for u in pedidos[q0:]) or any('koraedutech.com.br/jogar/' in x.url for x in popups[p0:])
    for _ in range(25):
        if abriu(): break
        pg.wait_for_timeout(200)
    ok(abriu(), f'{tag}: "Comece este curso" não abriu o curso no site {pedidos[q0:]}')
    ok(len(popups)==p0 or not pg.url.startswith(A.BASE), f'{tag}: abriu em outra aba, não na janela principal')
    ok(not [e for e in errs if 'koraedutech.com.br' not in e], f'{tag}: console {errs[:3]}')
    ctx.close()
  b.close()
print('\n'.join(falhas) or 'tudo certo')
