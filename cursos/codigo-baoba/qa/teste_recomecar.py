#!/usr/bin/env python3
"""Recomeçar do zero dentro do site.
Simula o site como ele é: o jogo roda num iframe isolado (blob), o progresso salvo no servidor é embutido
no HTML (mesmo shim do storage-shim.ts) e o site guarda as mudanças 1 s depois de cada aviso.
Confere os dois caminhos ("Recomeçar do zero" nos Ajustes e "Nova jornada" na tela inicial), tanto na hora
quanto depois de sair e entrar de novo no jogo."""
import json, sys
from playwright.sync_api import sync_playwright
import ambiente as A   # jogo (KORA_JOGO), servidor local e pasta de saída
BASE=A.BASE
html=open(sys.argv[1],encoding='utf-8').read() if len(sys.argv)>1 else A.html()
falhas=[]; ok=lambda c,m: c or falhas.append(m)

# mesmo código do buildShim do site (src/lib/storage-shim.ts)
SHIM_JS=r"""(function(){
function mk(d,notify){var s=Object.create(null);for(var k in d)s[k]=String(d[k]);
function snap(){var o={};for(var k in s)o[k]=s[k];return o}
function ch(){if(notify){try{parent.postMessage({type:"mg-progresso",data:snap()},"*")}catch(e){}}}
var api={getItem:function(k){k=String(k);return k in s?s[k]:null},
setItem:function(k,v){s[String(k)]=String(v);ch()},
removeItem:function(k){delete s[String(k)];ch()},
clear:function(){for(var k in s)delete s[k];ch()},
key:function(i){var ks=Object.keys(s);return i>=0&&i<ks.length?ks[i]:null}};
Object.defineProperty(api,"length",{get:function(){return Object.keys(s).length}});
return api}
var ls=mk(window.__INI__,true),ss=mk({},false);
try{Object.defineProperty(window,"localStorage",{configurable:true,get:function(){return ls}})}catch(e){}
try{Object.defineProperty(window,"sessionStorage",{configurable:true,get:function(){return ss}})}catch(e){}
})();"""
HOST="""<!doctype html><html><body style="margin:0"><script>
const JOGO=%s, SHIM=%s;
window.salvo=%s; let pend=null, tm=null;
function flush(){ clearTimeout(tm); if(pend){ salvo=pend; pend=null; } }
addEventListener('message',e=>{ const f=document.getElementById('jogo'); if(!f||e.source!==f.contentWindow||e.origin!=='null') return;
  const d=e.data; if(!d||d.type!=='mg-progresso') return; pend=d.data; clearTimeout(tm); tm=setTimeout(flush,1000); });
window.abrir=function(){ flush(); const v=document.getElementById('jogo'); if(v) v.remove();
  const g='<script>window.__MESTRES_GRIOTS__={completo:true,nome:"Ana Souza",arquivosBase:%s};window.__INI__='+JSON.stringify(salvo).replace(/</g,'\\\\u003c')+';'+SHIM+'<\\/script>';
  const b=new Blob([JOGO.replace('<head>','<head>'+g)],{type:'text/html'}); const f=document.createElement('iframe'); f.id='jogo';
  f.sandbox='allow-scripts allow-forms allow-popups allow-modals allow-downloads allow-popups-to-escape-sandbox allow-top-navigation-by-user-activation'; f.style='width:100vw;height:100vh;border:0';
  f.src=URL.createObjectURL(b); document.body.appendChild(f); };
abrir();
</script></body></html>"""

def progresso_cap5():
    S={'nome':'Ana','trat':'ela','cap':5,'passo':0,'feitos':{str(i):True for i in range(5)},'est':{},'buzios':[],'progs':{},'codigos':{},
       'okex':{},'port':{'atual':None,'etapa':0,'codigo':'','feitos':[],'entregas':{},'gh':{}},'prova':{},'musica':False,'vol':.6,'voz':False,
       'blips':True,'vel':2,'iniciado':True,'pontos':120}
    return {'mg_codigo_baoba_v3':json.dumps(S),'mg_codigo_baoba_abertura_v1':'1'}

def quadro(pg):
    pg.wait_for_timeout(300)
    fr=[x for x in pg.frames if x!=pg.main_frame][-1]
    fr.wait_for_function("typeof S!=='undefined'&&!!document.querySelector('#telas')",timeout=20000)
    return fr

def estado(fr):
    return fr.evaluate("({cap:S.cap,feitos:Object.keys(S.feitos||{}).length,iniciado:!!S.iniciado,pontos:S.pontos||0,musica:S.musica,voz:S.voz,trat:S.trat})")

with sync_playwright() as p:
    b=p.chromium.launch()
    for w,h in [(1366,768),(390,844),(844,390),(740,360)]:
        tag=f'{w}x{h}'
        for caminho in ['ajustes','nova']:
            pg=b.new_page(viewport={'width':w,'height':h}); errs=[]
            pg.on('pageerror',lambda e: errs.append(str(e)))
            pg.goto(A.pagina('_site_recomecar.html', HOST % (json.dumps(html).replace('</','<\\/'), json.dumps(SHIM_JS), json.dumps(progresso_cap5()), json.dumps(BASE)))); fr=quadro(pg); pg.wait_for_timeout(800)
            e0=estado(fr); ok(e0['cap']==5 and e0['feitos']==5, f'{tag}/{caminho}: progresso inicial não carregou {e0}')
            if caminho=='ajustes':
                fr.evaluate("abrirAjustes()"); pg.wait_for_timeout(300)
                bt=fr.locator('button:has-text("Recomeçar do zero")')
                ok(bt.count()==1, f'{tag}: botão Recomeçar do zero não aparece nos Ajustes')
                bt.scroll_into_view_if_needed(); bt.click(); pg.wait_for_timeout(200)
                fr.locator('button:has-text("Toque de novo para apagar tudo")').click()
                pg.wait_for_timeout(1500); fr=quadro(pg); pg.wait_for_timeout(500)
                e1=estado(fr)
                ok(e1['cap']==0 and e1['feitos']==0 and not e1['iniciado'] and e1['pontos']==0, f'{tag}/ajustes: na hora, o progresso continua {e1}')
                ok(e1['musica'] is False and e1['voz'] is False and e1['trat']=='ela', f'{tag}/ajustes: perdeu os ajustes de som ou o tratamento {e1}')
                ok(fr.locator('#abentrar').count()==1, f'{tag}/ajustes: não voltou à abertura, como na primeira visita')
                ok(fr.evaluate("document.documentElement.scrollWidth<=innerWidth+1"), f'{tag}/ajustes: rolagem lateral na abertura')
                pg.screenshot(path=A.captura(f'recomecar_{tag}.png'))
                fr.locator('#abpular').click(); pg.wait_for_timeout(900)
                ok(fr.locator('text=Comece a aventura').count()==1, f'{tag}/ajustes: depois da abertura, não mostra a tela inicial de quem começa')
                ok(fr.locator('text=Continuar a jornada').count()==0, f'{tag}/ajustes: ainda oferece Continuar a jornada')
                ok(fr.evaluate("!document.querySelector('.modal.aberto, #modal.on, .modal.on')"), f'{tag}/ajustes: janela dos Ajustes ficou aberta')
            else:
                fr.evaluate("telaInicial()"); pg.wait_for_timeout(300)
                ok(fr.locator('text=Continuar a jornada').count()==1, f'{tag}/nova: sem Continuar a jornada com progresso salvo')
                fr.locator('button:has-text("Nova jornada")').click(); pg.wait_for_timeout(1500)
                e1=estado(fr)
                ok(e1['cap']==0 and e1['feitos']==0 and e1['iniciado'] and e1['pontos']==0, f'{tag}/nova: na hora, o progresso continua {e1}')
            # sai do jogo e entra de novo, como quem volta ao site
            pg.wait_for_timeout(1300); pg.evaluate("abrir()"); fr=quadro(pg); pg.wait_for_timeout(800)
            e2=estado(fr)
            # a abertura já foi vista (ou pulada) depois de recomeçar, então não volta
            ok(fr.locator('#abentrar').count()==0, f'{tag}/{caminho}: a abertura voltou ao entrar de novo')
            ok(fr.locator('text=Continuar a jornada').count()==(1 if caminho=='nova' else 0), f'{tag}/{caminho}: tela inicial errada ao entrar de novo')
            ok(e2['cap']==0 and e2['feitos']==0 and e2['pontos']==0, f'{tag}/{caminho}: ao entrar de novo, o progresso antigo voltou {e2}')
            # e sair logo depois de recomeçar, antes de 1 s, também não pode trazer o antigo de volta
            ok(not errs, f'{tag}/{caminho}: erros {errs[:3]}')
            pg.close()
    b.close()
print('\n'.join(falhas) or 'tudo certo')
