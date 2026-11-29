# Cópia de tela.py (testes próprios do Pulsar), com caminhos relativos e o jogo lido de KORA_JOGO.
import asyncio,sys,json
from playwright.async_api import async_playwright
from ambiente import URL, ARQ_URL, captura, site, pagina_site  # caminhos e servidor locais (ver ambiente.py)

SZ=[(390,844),(1366,768),(844,390),(740,360)]
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(args=['--mute-audio']);falhas=[]
    for (w,h) in SZ:
      pg=await (await b.new_context(viewport={'width':w,'height':h})).new_page();err=[]
      pg.on('pageerror',lambda e:err.append(str(e)[:150]))
      await pg.add_init_script("localStorage.setItem('mg_pulsar_abertura_v1','1');"+site('Ana'))
      await pg.goto(URL);await pg.wait_for_timeout(1500)
      await pg.evaluate("()=>{var S=__pulsar.state();S.profile={name:'Ana',avatar:'avatar_preta_f',trat:'a'};S.project='padaria';S.rm=true;S.completo=true;}")
      for cap,ini in [(2,2),(3,4),(4,8),(5,2),(8,2),(9,3),(10,5),(11,2),(14,3),(15,2),(16,5)]:
        await pg.evaluate(f"()=>{{var S=__pulsar.state();S.gv=99;S.project='{"padaria" if cap<7 else ("loja" if cap<13 else "ong")}';S.cur={{ch:{cap},step:{ini}}};__pulsar.runChapter({cap});}}")
        await pg.wait_for_timeout(400)
        n=await pg.evaluate("__pulsar.GUIAS['cap%d'].quadros.length"%cap);k=0
        while True:
          r=await pg.evaluate("""()=>{var W=document.getElementById('gWrap');if(!W)return null;var vw=innerWidth,vh=innerHeight;function inside(el){var r=el.getBoundingClientRect();return r.left>=-1&&r.right<=vw+1&&r.top>=-1&&r.bottom<=vh+1&&r.width>0;}
var hl=document.querySelector('#gCode li.hl'),pn=document.getElementById('gPainel');var hv=true;if(hl){var a=hl.getBoundingClientRect(),b=pn.getBoundingClientRect();hv=a.top>=b.top-2&&a.top<b.bottom-10;}
return {cont:document.getElementById('gCont').textContent,prox:document.getElementById('gProx').textContent,ant:inside(document.getElementById('gAnt')),px:inside(document.getElementById('gProx')),rev:!!document.getElementById('gRev'),hlv:hv,lat:document.documentElement.scrollWidth>vw||pn.scrollWidth>pn.clientWidth+1}}""")
          if r is None: break
          k+=1
          if r['prox']=='Continue' and not r['cont'].startswith(str(n)+' '): falhas.append((w,cap,'Continue antes do fim',r))
          if not(r['ant'] and r['px']): falhas.append((w,cap,'botão cortado',r))
          if not r['hlv']: falhas.append((w,cap,'destaque fora',r['cont']))
          if r['lat']: falhas.append((w,cap,'rolagem lateral',r['cont']))
          if cap==2 and r['cont'].startswith('4 ') : await pg.screenshot(path=captura(f's_{w}_c2q4.png'))
          if cap in (8,9,10,14,16) and r['cont'].startswith('6 '): await pg.screenshot(path=captura(f's_{w}_c{cap}q6.png'))
          if r['rev']:
            await pg.keyboard.press('ArrowRight');await pg.wait_for_timeout(80)
            still=await pg.evaluate("!!document.getElementById('gWrap')&&document.getElementById('gCont').textContent")
            if still!=r['cont']: falhas.append((w,cap,'avançou sem revelar',r['cont']))
            if cap==2 and r['cont'].startswith('4 '): await pg.screenshot(path=captura(f's_{w}_c2q4rev.png'))
          await pg.keyboard.press('ArrowRight');await pg.wait_for_timeout(60)
          if k>60: falhas.append((w,cap,'laço'));break
        if k!=n: falhas.append((w,cap,'quadros vistos',k,n))
        after=await pg.evaluate("document.querySelector('#ov .card .tag')&&document.querySelector('#ov .card').innerText.slice(0,60)")
        if not after or 'Resumo para consultar' not in after: falhas.append((w,cap,'cartão seguinte sem selo',after))
      print(w,h,'erros',err)
    FALHAS_G.extend(falhas);print('FALHAS',json.dumps(falhas,ensure_ascii=False)[:2000]);await b.close()
FALHAS_G=[]
asyncio.run(main())

print('tudo certo' if not FALHAS_G else f'{len(FALHAS_G)} falha(s)')
