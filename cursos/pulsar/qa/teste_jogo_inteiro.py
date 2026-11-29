# Cópia de test_fin.py (testes próprios do Pulsar), com caminhos relativos e o jogo lido de KORA_JOGO.
import asyncio, sys
from playwright.async_api import async_playwright
from ambiente import URL, ARQ_URL, captura, site, pagina_site  # caminhos e servidor locais (ver ambiente.py)

GOODS={'campanha v1':'Você é redator de redes sociais da Jatobá Moda Circular, brechó de retalho no Bom Retiro. Crie 5 posts para o lançamento. Use apenas os fatos abaixo: 40 peças, R$ 89 a R$ 189. Responda em tabela com legenda, chamada para ação, hashtags e texto alternativo da imagem. Tom acolhedor. Não invente dados; se faltar informação, avise.',
'campanha v2':'Você é redator da Jatobá, brechó de retalho. Use apenas os fatos abaixo: 40 peças, R$ 89. Público: mulheres de 40 a 60 anos. Peça diversidade de corpos, idades e cores de pele, e pessoas com deficiência. Evite estereótipos e etarismo. Crie um roteiro de vídeo de 30 segundos e posts em tabela. Não invente dados.',
'revisora':'Você é revisor de campanhas. Compare apenas com os fatos abaixo. Para cada problema, liste em tabela: frase, tipo (afirmação sem prova, estereótipo, tom ou tamanho) e sugestão de correção. Não altere o que está correto.',
'resumo por partes':'Você é redator de uma ONG. Resuma o trecho para doadores. Use apenas o texto abaixo. Em até 5 tópicos. Mantenha os números exatamente como estão, sem arredondar. Não inclua nomes ou endereço de crianças. Não invente; se faltar informação, avise.',
'formatos':'Use apenas o relatório abaixo, 120 crianças. Crie 5 slides para a fundação e uma mensagem de WhatsApp curta, até 4 linhas, para as pessoas do bairro. Os números devem ser exatamente iguais. Use nome fictício e não inclua endereço nem dados pessoais. Não invente.'}
GOOD="""PAPEL
Você é o atendente virtual da Padaria Trigo Dourado, na Vila Aurora. Funciona de terça a domingo das 6h às 20h.
TAREFA: Responda as dúvidas dos clientes e anote encomendas de bolo de aniversário (mínimo 1 kg, 48 h de antecedência). No feriado abre até 12h.
Use apenas as informações abaixo do cardápio: Pão francês R$ 1,00; Sonho R$ 6,00; Café R$ 4,00.
Seja simpático e educado, em até 3 frases curtas. Não invente preços. Se não souber, diga que vai confirmar com a padaria e encaminhe para um atendente.
Não peça CPF; peça apenas o necessário.
Exemplo: Cliente: tem croissant? Atendente: não temos, mas temos sonho."""
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(args=['--mute-audio'])
        pg=await b.new_page(viewport={'width':390,'height':844})
        await pg.add_init_script("try{localStorage.setItem('mg_pulsar_abertura_v1','1')}catch(e){};"+site()+"")
        errs=[]
        pg.on('console',lambda m: errs.append(m.text) if m.type=='error' else None)
        pg.on('pageerror',lambda e: errs.append(str(e)))
        pg.on('response',lambda r: errs.append(str(r.status)+' '+r.url) if r.status>=400 and 'final-pulsar' not in r.url else None)
        await pg.goto(URL); await pg.wait_for_selector('#carregando',state='detached',timeout=10000)
        await pg.click('#bNew')
        await pg.click('#bAvOk'); print('err1:',await pg.inner_text('#avErr'))
        await pg.click('#avGrid button >> nth=2')
        await pg.click('#segTrat button >> nth=1')
        await pg.click('#bAvOk')
        shots=0
        for it in range(5000):
            await pg.wait_for_timeout(60)
            vis=lambda sel: pg.is_visible(sel)
            if await vis('#projects.on'):
                done=await pg.evaluate('window.__pulsar.state().done')
                idx=0 if 6 not in done else (1 if 12 not in done else 2)
                await pg.click('#projList button >> nth=%d'%idx); continue
            if await vis('#map.on'):
                # find first non-done chapter play button
                done=await pg.evaluate('window.__pulsar.state().done')
                if 6 in done and 12 in done and 18 in done: break
                if (6 in done and await pg.evaluate('window.__pulsar.state().project')=='padaria') or (12 in done and await pg.evaluate('window.__pulsar.state().project')=='loja'):
                    await pg.click('#bProj'); continue
                btns=pg.locator('#chList .ch .pill')
                # click 'Jogar'/'Continuar'
                n=await btns.count(); clicked=False
                for i in range(n):
                    t=await btns.nth(i).inner_text()
                    if t in ('Jogar','Continuar'):
                        await btns.nth(i).click(); clicked=True; break
                if not clicked: print('no play btn'); break
                continue
            if await vis('#ov.on'):
                if await vis('#tA'):
                    mode=await pg.inner_text('#ov .head')
                    if await vis('#tNext'): await pg.click('#tNext'); continue
                    txt=await pg.input_value('#tA')
                    key=[k for k in GOODS if k in mode]
                    if key: await pg.fill('#tA',GOODS[key[0]]); await pg.click('#tGo'); await pg.wait_for_timeout(200); continue
                    if 'rascunho' in mode: await pg.fill('#tA','Você é atendente da padaria. Responda os clientes sobre preços e horários.')
                    else: await pg.fill('#tA',GOOD)
                    await pg.click('#tGo'); await pg.wait_for_timeout(200)
                    if shots==0 and 'v2' in mode:
                        await pg.screenshot(path=captura('s_term.png')); shots=1
                    continue
                if await vis('#spGo'):
                    await pg.click('#spGo'); await pg.wait_for_timeout(150); continue
                for sel in ['#pL']:
                    if await vis(sel):
                        await pg.fill(sel,'Aprendi que a IA inventa preços quando eu não dou uma fonte única e que dado real não se cola.'); await pg.click('#pOk'); break
                else:
                    opts=pg.locator('#ov .opt:not(.mono)')
                    if await opts.count() and not await vis('#qn') and not await vis('#xn'):
                        try:
                            await pg.locator('#ov .opt[data-k="0"]').first.click(timeout=3000)
                        except Exception as e:
                            pass
                        continue
                    for sel in ['#gProx','#vSk','#fvSk','#plOk','#pmMenu','#tmOk','#cOk','#bOk','#eN','#qn','#xn','#xc','#gOk','#iS','#fOk','#cOk','#tNext','#okA','#hOk','#tmOk','#sOk']:
                        if await vis(sel):
                            if sel=='#cOk' and await vis('#certBox'):
                                await pg.wait_for_timeout(1500)
                                await pg.screenshot(path=captura('s_cert_%d.png')%it+'')
                            await pg.click(sel); break
                    else:
                        print('stuck overlay', (await pg.inner_text('#ov'))[:200]); break
                continue
            if await vis('#cho button'):
                await pg.click('#cho button[data-k="0"]'); continue
            await pg.click('#dbox')
            if it==25: await pg.screenshot(path=captura('s_scene.png'))
        st=await pg.evaluate('window.__pulsar.state()')
        print('projects',st.get('pp',{}).keys(),'proj',st['project'])
        print('guias vistas',await pg.evaluate('window.__gv||0'));print('done',st['done'],'ach',st['ach'],'best',st['best'],'tests',st['tests'],'iv',st['interview'],'end',st['ending'],'bars',st['bars'])
        sw=await pg.evaluate('document.documentElement.scrollWidth')
        print('scrollWidth',sw)
        # reload persistence
        await pg.reload(); await pg.wait_for_timeout(300)
        print('cont visible',await pg.is_visible('#bCont'))
        await pg.click('#bCont'); await pg.wait_for_timeout(300)
        print('map on',await pg.is_visible('#map.on'))
        await pg.screenshot(path=captura('s_map.png'),full_page=True)
        print('errors',errs)
        global VEREDITO
        VEREDITO=[m for c,m in [(all(x in st['done'] for x in (6,12,18)),'os 3 projetos não chegaram ao fim'),(sw<=390,'rolagem lateral no mapa'),(not errs,'erros no console ou respostas 4xx'),(await pg.is_visible('#map.on'),'Continue não volta ao diário depois de recarregar')] if not c]
        await b.close()
VEREDITO=['teste não terminou']
asyncio.run(main())
print('tudo certo' if not VEREDITO else '1 erro: '+'; '.join(VEREDITO))
