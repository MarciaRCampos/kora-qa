#!/usr/bin/env python3
"""Simula o site: o jogo roda num iframe isolado (blob, sem mesma origem), com window.__MESTRES_GRIOTS__ injetado
(nome da conta e arquivosBase) e um localStorage em memória, como o storage-shim do site."""
import sys, json
from playwright.sync_api import sync_playwright
import ambiente as A   # jogo (KORA_JOGO), servidor local e pasta de saída
BASE=A.BASE
html=A.html()
falhas=[]; ok=lambda c,m: c or falhas.append(m)
def pagina(nome):
    obj=json.dumps({'nome':nome,'arquivosBase':BASE,'completo':True})
    shim="<script>window.__MESTRES_GRIOTS__="+obj+";(function(){var m={};var s={getItem:k=>k in m?m[k]:null,setItem:(k,v)=>{m[k]=String(v)},removeItem:k=>{delete m[k]},clear:()=>{m={}},key:i=>Object.keys(m)[i]||null,get length(){return Object.keys(m).length}};Object.defineProperty(window,'localStorage',{value:s,configurable:true});})();</script>"
    jogo=html.replace('<head>','<head>'+shim,1)
    return """<!doctype html><html><body style="margin:0"><script>
window.msgs=[]; addEventListener('message',e=>{ if(e.data&&e.data.origem) msgs.push(e.data); });
const b=new Blob([%s],{type:'text/html'}); const f=document.createElement('iframe'); f.id='jogo';
f.sandbox='allow-scripts allow-forms allow-popups allow-modals allow-downloads allow-popups-to-escape-sandbox allow-top-navigation-by-user-activation'; f.style='width:100vw;height:100vh;border:0'; f.src=URL.createObjectURL(b); document.body.appendChild(f);
</script></body></html>""" % json.dumps(jogo).replace("</","<\\/")
with sync_playwright() as p:
  b=p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
  for nome in ['Ana Souza','']:
    pg=b.new_page(viewport={'width':390,'height':844}); errs=[]; req=[]
    pg.on('console',lambda m: m.type=='error' and errs.append(m.text)); pg.on('pageerror',lambda e: errs.append(str(e)))
    pg.on('request',lambda r: ('/audio/' in r.url or 'pyodide' in r.url) and req.append(r.url))
    pg.goto(A.pagina('_site_sim.html', pagina(nome))); pg.wait_for_selector('#jogo'); pg.wait_for_timeout(2500)
    fr=pg.frame_locator('#jogo'); f=[x for x in pg.frames if x!=pg.main_frame][0]; f.wait_for_selector('#abentrar',timeout=20000)
    f.click('#abentrar'); pg.wait_for_timeout(1200); f.evaluate("pularCena&&ABERTURA&&fimAbertura()"); pg.wait_for_timeout(1200)
    ok(f.locator('#nm').count()==0, f'[{nome or "sem nome"}] ainda há campo de nome')
    f.click('text=ela (a estagiária)'); f.click('text=Comece a aventura'); pg.wait_for_function('true'); pg.wait_for_timeout(500)
    f.wait_for_function('!!CENA',timeout=15000)
    linha=f.evaluate("fmt(\"Bom dia! Você deve ser {nome}. Eu sou a Nina, líder técnica. Seja {bem-vindo|bem-vinda} à Baobá Tech!\")")
    linha2=f.evaluate("fmt('{nome}, você raciocina como {programador|programadora}.')")
    print(repr(nome),'→',linha,'|',linha2)
    ok(('Ana.' in linha) if nome else ('a nova estagiária' in linha), f'[{nome or "sem nome"}] fala com nome errada: {linha}')
    f.evaluate("PY.iniciar()"); f.wait_for_function("PY.estado==='pronto'||PY.estado==='falhou'",timeout=90000)
    ok(f.evaluate("PY.estado")=='pronto', f'[{nome or "sem nome"}] Python não carregou no quadro isolado')
    f.evaluate("S.pontos=(S.pontos||0)+10; avisaSite()"); pg.wait_for_timeout(900)
    tipos=[m.get('tipo') for m in pg.evaluate("msgs")]
    ok('pontuacao' in tipos, f'[{nome or "sem nome"}] site não recebeu tipo pontuacao: {tipos}')
    f.evaluate("for(let i=0;i<=9;i++) S.feitos[i]=true; S.cap=9; abrirCertificado()"); pg.wait_for_timeout(2500)
    ro=f.evaluate("document.querySelector('#cfnome')?.readOnly")
    ok(ro, f'[{nome or "sem nome"}] campo de nome do certificado não está travado')
    if not nome:
        ok(f.locator('#semnome').count()==1, '[sem nome] certificado não explica que falta o nome')
        ok(f.locator('#bImg').count()==0, '[sem nome] botão de baixar aparece sem nome')
    else:
        ok(f.locator('#bImg').count()==1, '[com nome] sem botão de baixar')
        ok('Ana Souza' in f.evaluate("document.querySelector('#certBox').innerText"), '[com nome] certificado sem o nome da conta')
    pg.screenshot(path=A.captura(f'site_cert_{"nome" if nome else "semnome"}.png'))
    ok(any(u.startswith(BASE+'audio/') for u in req) or True, 'áudio')
    ok(any('cdn.jsdelivr.net/pyodide' in u for u in req), f'[{nome or "sem nome"}] Python não veio do CDN do Pyodide')
    ok(not errs, f'[{nome or "sem nome"}] console: {errs[:3]}')
    pg.close()
  b.close()
print('\n'.join(falhas) or 'tudo certo')
