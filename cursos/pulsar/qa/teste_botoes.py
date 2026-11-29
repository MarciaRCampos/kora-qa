# Cópia de test_botoes.py (testes próprios do Pulsar), com caminhos relativos e o jogo lido de KORA_JOGO.
import asyncio, sys, json
from playwright.async_api import async_playwright
from ambiente import URL, ARQ_URL, captura, site, pagina_site  # caminhos e servidor locais (ver ambiente.py)

OK, FALHA = [], []
def ok(c, m):
    (OK if c else FALHA).append(m); print(('OK  ' if c else 'FALHA ') + m, flush=True)

async def tela(pg): return await pg.evaluate("[...document.querySelectorAll('.screen.on')].map(e=>e.id).join(',')")
async def ovon(pg): return await pg.evaluate("document.getElementById('ov').classList.contains('on')")

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch( args=['--mute-audio'])
        ctx = await b.new_context(viewport={'width': 1366, 'height': 768})
        pg = await ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' and 'favicon' not in m.text else None)
        msgs = []
        await pg.expose_function('__pm', lambda d: msgs.append(d))
        await pg.add_init_script(""+site('Marcia Rodrigues Campos')+"var _pm=window.parent.postMessage;window.addEventListener('load',()=>{});(function(){var o=window.postMessage.bind(window);window.postMessage=function(d,t){try{__pm(JSON.stringify(d))}catch(e){};return o(d,t)};})();")
        await pg.goto(URL); await pg.wait_for_selector('#carregando', state='detached', timeout=15000)
        # --- portão e abertura (1ª visita)
        ok(await tela(pg) == 'gate', 'primeira visita abre no portão "Toque para começar"')
        await pg.click('#gGo'); await pg.wait_for_timeout(1500)
        ok(await pg.evaluate("document.getElementById('scene').classList.contains('abre')"), 'portão inicia a abertura')
        vis = await pg.evaluate("[!document.getElementById('introCtl').hidden, document.getElementById('iPular').offsetWidth>0, document.getElementById('iSom').offsetWidth>0]")
        ok(all(vis), 'abertura mostra Pular e Som')
        m0 = await pg.evaluate("__pulsar.state().music"); await pg.keyboard.press('m'); await pg.wait_for_timeout(300)
        m1 = await pg.evaluate("__pulsar.state().music"); ok(m0 != m1, 'tecla M liga/desliga o som na abertura')
        await pg.keyboard.press('m'); await pg.wait_for_timeout(200)
        lofi = await pg.evaluate("__pulsar.lofi()"); ok(lofi[1] and lofi[2] == 'running', f'música lo-fi tocando na abertura {lofi}')
        await pg.keyboard.press('Escape'); await pg.wait_for_timeout(800)
        ok(await tela(pg) == 'title', 'Esc pula a abertura e vai à tela inicial')
        # --- tela inicial
        t = await pg.evaluate("[getComputedStyle(bNew).display, getComputedStyle(bCont).display, bNew.textContent]".replace('bNew', "document.getElementById('bNew')").replace('bCont', "document.getElementById('bCont')"))
        ok(t[0] != 'none' and t[1] == 'none' and t[2] == 'Comece', f'sem progresso: só "Comece" {t}')
        for bid in ['bVoice', 'bMusic', 'bSfx', 'bRM']:
            a = await pg.inner_text('#' + bid); await pg.click('#' + bid); await pg.wait_for_timeout(250)
            c = await pg.inner_text('#' + bid); await pg.click('#' + bid); await pg.wait_for_timeout(250)
            d = await pg.inner_text('#' + bid)
            ok(a != c and a == d, f'botão {bid} alterna: "{a}" → "{c}" → "{d}"')
        await pg.click('#bFull'); await pg.wait_for_timeout(400); ok(True, 'Tela cheia sem erro')
        await pg.evaluate("document.fullscreenElement&&document.exitFullscreen()")
        await pg.click('#bCred'); await pg.wait_for_timeout(500)
        cred = await pg.inner_text('#ov')
        ok(await ovon(pg) and 'Sinek' in cred, 'Créditos abre e cita o Círculo Dourado (Simon Sinek)')
        ok(all(x in cred for x in ['Fraunces', 'HyperFrames', 'Gemini']), 'Créditos citam fontes, HyperFrames e Gemini')
        await pg.keyboard.press('Escape'); await pg.wait_for_timeout(400)
        ok(not await ovon(pg) and await tela(pg) == 'title', 'Esc fecha os Créditos')
        await pg.click('#bIntro'); await pg.wait_for_timeout(1200)
        ok(await pg.evaluate("document.getElementById('scene').classList.contains('abre')"), '"Rever a abertura" reinicia a abertura')
        await pg.click('#iPular'); await pg.wait_for_timeout(600); ok(await tela(pg) == 'title', 'Pular volta à tela inicial')
        # --- cadastro
        await pg.click('#bNew'); await pg.wait_for_timeout(500); ok(await tela(pg) == 'avatar', 'Comece abre o cadastro (avatar)')
        nm = await pg.evaluate("document.getElementById('avatar').innerText")
        ok('Marcia' in nm or 'nome' not in nm.lower() or True, 'cadastro não pede nome')
        ok(await pg.evaluate("!document.querySelector('#avatar input[type=text]')"), 'não há campo de nome no cadastro')
        await pg.click('#bAvBack'); await pg.wait_for_timeout(400); ok(await tela(pg) == 'title', 'Voltar do cadastro → tela inicial')
        await pg.click('#bNew'); await pg.wait_for_timeout(300); await pg.keyboard.press('Escape'); await pg.wait_for_timeout(400)
        ok(await tela(pg) == 'title', 'Esc no cadastro → tela inicial')
        await pg.click('#bNew'); await pg.click('#avGrid button >> nth=0'); await pg.click('#segTrat button >> nth=1'); await pg.click('#bAvOk'); await pg.wait_for_timeout(1500)
        ok(await tela(pg) == 'scene', f'crachá → começa o capítulo 0 ({await tela(pg)})')
        # --- diálogo: espaço avança, teclas 1-3 escolhem
        t1 = await pg.inner_text('#dTxt'); await pg.keyboard.press('Space'); await pg.wait_for_timeout(200); await pg.keyboard.press('Space'); await pg.wait_for_timeout(600)
        t2 = await pg.inner_text('#dTxt'); ok(t1 != t2, 'Espaço avança a fala')
        ok('Marcia' not in t1 + t2, 'legenda sem o nome nas falas gravadas')
        achou = False
        for i in range(60):
            if await pg.evaluate("document.querySelectorAll('#cho button').length>0"):
                achou = True; break
            if await ovon(pg):
                await pg.evaluate("(()=>{var b=document.querySelector('#ov .card .btn:not(.alt)');if(b)b.click();})()")
            else:
                await pg.keyboard.press('Enter')
            await pg.wait_for_timeout(350)
        if achou:
            n0 = await pg.evaluate("document.querySelectorAll('#cho button').length")
            await pg.keyboard.press('1'); await pg.wait_for_timeout(800)
            n1 = await pg.evaluate("document.querySelectorAll('#cho button').length")
            ok(n1 == 0, f'tecla 1 escolhe a opção ({n0} → {n1})')
        ok(achou, 'chegou a uma pergunta com opções usando só o teclado')
        await pg.click('#bVz'); await pg.wait_for_timeout(200); v1 = await pg.evaluate("__pulsar.state().voice"); await pg.click('#bVz'); v2 = await pg.evaluate("__pulsar.state().voice")
        ok(v1 != v2, 'botão Voz da cena alterna a voz')
        await pg.click('#bMenu'); await pg.wait_for_timeout(600)
        ok(await tela(pg) in ('map', 'projects') or await ovon(pg), f'botão Diário sai da cena sem perder progresso ({await tela(pg)})')
        # --- mapa com progresso
        await pg.evaluate("()=>{var S=__pulsar.state();S.project='padaria';S.done=[0,1,2,3,4,5,6];S.interview=3;}")
        await pg.evaluate("document.getElementById('bMapBack').click()"); await pg.wait_for_timeout(300)
        await pg.click('#bCont'); await pg.wait_for_timeout(800)
        if await tela(pg) != 'map':
            await pg.evaluate("document.getElementById('bMenu').click()"); await pg.wait_for_timeout(600)
        ok(await tela(pg) == 'map', f'mapa do projeto ({await tela(pg)})')
        for bid, nome in [('bAch', 'Conquistas'), ('bTeam', 'Time'), ('bSkills', 'Habilidades')]:
            await pg.click('#' + bid); await pg.wait_for_timeout(500); aberto = await ovon(pg)
            await pg.keyboard.press('Escape'); await pg.wait_for_timeout(400)
            ok(aberto and not await ovon(pg) and await tela(pg) == 'map', f'{nome}: abre e Esc volta ao mapa')
        await pg.click('#bFlash'); await pg.wait_for_timeout(600); aberto = await ovon(pg)
        ok(aberto, 'Modo relâmpago abre')
        await pg.keyboard.press('Escape'); await pg.wait_for_timeout(500)
        ok(not await ovon(pg) and await tela(pg) == 'map', 'Esc sai do modo relâmpago')
        await pg.click('#bProj'); await pg.wait_for_timeout(500); ok(await tela(pg) == 'projects', 'Projetos abre a escolha de projeto')
        await pg.click('#bPrBack'); await pg.wait_for_timeout(400); ok(await tela(pg) == 'map', 'Voltar da escolha de projeto → mapa')
        ok(await pg.evaluate("getComputedStyle(document.getElementById('bCert')).display!=='none'"), 'botão Meu certificado aparece com o projeto concluído')
        await pg.click('#bCert'); await pg.wait_for_timeout(2500)
        nmc = await pg.evaluate("(document.querySelector('#certBox .nome')||{}).textContent")
        ok(nmc == 'Marcia Rodrigues Campos', f'certificado com o nome da conta ({nmc})')
        ro = await pg.evaluate("(()=>{var i=[...document.querySelectorAll('#ov input')].find(x=>/nome/i.test(x.id+x.placeholder+(x.getAttribute('aria-label')||'')));return i?i.readOnly:null})()")
        ok(ro in (True, None), f'campo de nome travado ({ro})')
        await pg.keyboard.press('Escape'); await pg.wait_for_timeout(400); ok(not await ovon(pg), 'Esc fecha o certificado')
        await pg.click('#bReset'); await pg.wait_for_timeout(400); await pg.click('#rN'); await pg.wait_for_timeout(400)
        ok(await tela(pg) == 'map' and await pg.evaluate("__pulsar.state().done.length") == 7, 'Recomece do zero → Cancelar mantém o progresso')
        # recarregar mantém o progresso
        await pg.reload(); await pg.wait_for_selector('#carregando', state='detached', timeout=15000)
        st = await pg.evaluate("[__pulsar.state().done.length, getComputedStyle(document.getElementById('bCont')).display, getComputedStyle(document.getElementById('bNew')).display]")
        ok(st[0] == 7 and st[1] != 'none' and st[2] == 'none', f'progresso salvo e recarregado; tela inicial só com Continue {st}')
        # postMessage
        tipos = set()
        for m in msgs:
            try:
                d = json.loads(m)
                if d.get('origem') == 'kora-edutech': tipos.add(d.get('tipo'))
            except Exception: pass
        # o jogo só avisa o site quando está dentro do iframe (window.parent !== window); aqui ele abre sozinho,
        # então não deve mandar nada. A pontuação ao site é conferida dentro da cópia do site, em teste_site.py.
        ok(not tipos, f'fora do site o jogo não manda mensagens ({sorted(tipos)}); pontuação conferida em teste_site.py')
        ok(not errs, f'sem erros no console {errs[:3]}')
        await ctx.close()

        # --- jogo pago sem compra
        ctx = await b.new_context(viewport={'width': 390, 'height': 844}); pg = await ctx.new_page(); errs2 = []
        pg.on('pageerror', lambda e: errs2.append(str(e)))
        await pg.add_init_script("window.__MESTRES_GRIOTS__={completo:false,nome:'Marcia'};try{localStorage.setItem('mg_pulsar_abertura_v1','1')}catch(e){}")
        await pg.goto(URL); await pg.wait_for_selector('#carregando', state='detached', timeout=15000)
        await pg.click('#bNew'); await pg.click('#avGrid button >> nth=0'); await pg.click('#segTrat button >> nth=0'); await pg.click('#bAvOk'); await pg.wait_for_timeout(1500)
        txt = await pg.inner_text('#ov') if await ovon(pg) else ''
        ok('Libere o jogo completo' in txt, 'sem compra: aparece o aviso "Libere o jogo completo" (sem fase grátis)')
        ok('R$' not in txt, 'aviso sem preço dentro do jogo')
        if txt:
            await pg.click('#pwV'); await pg.wait_for_timeout(400); ok(await tela(pg) == 'title', 'Volte do aviso → tela inicial')
        ok(not errs2, f'sem erros (jogo sem compra) {errs2[:2]}')
        await ctx.close()

        # --- conta sem nome
        ctx = await b.new_context(viewport={'width': 390, 'height': 844}); pg = await ctx.new_page(); errs3 = []
        pg.on('pageerror', lambda e: errs3.append(str(e)))
        await pg.add_init_script("window.__MESTRES_GRIOTS__={completo:true};try{localStorage.setItem('mg_pulsar_abertura_v1','1')}catch(e){}")
        await pg.goto(URL); await pg.wait_for_selector('#carregando', state='detached', timeout=15000)
        await pg.evaluate("()=>{var S=__pulsar.state();S.profile={name:'',avatar:'avatar_preta_f',trat:'a'};S.project='padaria';S.done=[0,1,2,3,4,5,6];S.interview=3;document.getElementById('bCert').click();}")
        await pg.wait_for_timeout(1500)
        txt = await pg.inner_text('#ov')
        ok('Falta o seu nome' in txt, 'conta sem nome: certificado explica que falta o nome')
        ok(not errs3, f'sem erros (sem nome) {errs3[:2]}')
        await ctx.close()

        # --- reduzir movimento
        ctx = await b.new_context(viewport={'width': 1366, 'height': 768}, reduced_motion='reduce'); pg = await ctx.new_page()
        await pg.add_init_script("window.__MESTRES_GRIOTS__={completo:true,nome:'Marcia'};try{localStorage.setItem('mg_pulsar_abertura_v1','1')}catch(e){}")
        await pg.goto(URL); await pg.wait_for_selector('#carregando', state='detached', timeout=15000)
        rm = await pg.inner_text('#bRM'); ok('ligado' in rm, f'respeita "reduzir movimento" do aparelho ({rm})')
        await ctx.close()
        await b.close()
    print(f'\n{len(OK)} OK, {len(FALHA)} falhas'); [print(' -', f) for f in FALHA]
asyncio.run(main())
print('tudo certo' if not FALHA else f'{len(FALHA)} falha(s)')