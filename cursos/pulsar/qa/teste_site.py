# Cópia de tsf_pasta.py (testes próprios do Pulsar), com caminhos relativos e o jogo lido de KORA_JOGO.
import asyncio, json, os
from playwright.async_api import async_playwright
from ambiente import URL, ARQ_URL, captura, site, pagina_site  # caminhos e servidor locais (ver ambiente.py)

OK, FALHA = [], []
def ok(c, m):
    (OK if c else FALHA).append(m); print(('OK  ' if c else 'FALHA ') + m, flush=True)

async def run(p, bn, w, h):
    tag = f'[{bn} {w}x{h}]'
    if bn == 'chromium':
        b = await p.chromium.launch( args=['--autoplay-policy=no-user-gesture-required','--mute-audio'])
    else:
        b = await p.webkit.launch()
    ctx = await b.new_context(viewport={'width': w, 'height': h}, accept_downloads=True)
    pg = await ctx.new_page(); errs = []; dls = []; pops = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' and 'favicon' not in m.text and '404' not in m.text else None)
    pg.on('download', lambda d: dls.append(d.suggested_filename))
    ctx.on('page', lambda np_: pops.append(np_))
    await pg.add_init_script("window.__msgs=[];window.addEventListener('message',e=>{try{if(e.data&&e.data.origem==='kora-edutech')window.__msgs.push(e.data)}catch(_){} });")
    await pg.goto(pagina_site()); await pg.wait_for_timeout(3500)
    fr = [f for f in pg.frames if f != pg.main_frame][0]
    await fr.wait_for_function("window.__pulsar", timeout=20000)
    ok(await fr.evaluate("location.protocol") == 'blob:', f'{tag} jogo roda em iframe blob com sandbox, como no site')
    # estado: padaria concluída até a entrevista, parado no passo do certificado
    await fr.evaluate("""()=>{try{localStorage.setItem('mg_pulsar_abertura_v1','1')}catch(e){};var S=__pulsar.state();S.profile={name:'Marcia',avatar:'avatar_preta_f',trat:'a'};S.project='padaria';S.done=[0,1,2,3,4,5];S.interview=3;S.cur={ch:6,step:6};S.prompts={};S.prompt='Você é o atendente';S.gh='marcia-campos';}""")
    await fr.evaluate("()=>{[...document.querySelectorAll('.screen')].forEach(s=>s.classList.remove('on'));document.getElementById('title').classList.add('on');}")
    await fr.evaluate("document.getElementById('bCont').style.display='block'")
    await fr.click('#bCont'); await pg.wait_for_timeout(2500)
    # vídeo do final
    v = await fr.evaluate("(()=>{var v=document.querySelector('#fvid video');if(!v)return null;return {src:(v.currentSrc||v.src||'').slice(0,40),t:v.currentTime,vert:innerHeight>innerWidth,vis:getComputedStyle(document.getElementById('fvid')).display}})()")
    ok(v is not None and v['vis'] != 'none', f'{tag} vídeo do final aparece {v and {k: v[k] for k in ("t","vert","vis")}}')
    await pg.wait_for_timeout(2500)
    v2 = await fr.evaluate("(()=>{var v=document.querySelector('#fvid video');return v?[v.currentTime,v.paused,v.videoWidth,v.videoHeight]:null})()")
    ok(v2 is not None and v2[0] > 0.5, f'{tag} vídeo tocando {v2}')
    if v2 and v2[2]:
        vert = h > w
        ok((v2[3] > v2[2]) == vert, f'{tag} versão certa do vídeo ({"9:16" if vert else "16:9"}) {v2[2]}x{v2[3]}')
    sk = await fr.evaluate("!!document.getElementById('fvSk')")
    if sk: await fr.click('#fvSk')
    await pg.wait_for_timeout(1500)
    # despedida: legendas
    falas = []
    for i in range(40):
        t = await fr.evaluate("(document.getElementById('dTxt')||{}).textContent||''")
        if t and (not falas or falas[-1] != t): falas.append(t)
        if await fr.evaluate("document.getElementById('ov').classList.contains('on')"): break
        await fr.evaluate("document.getElementById('stage').click()"); await pg.wait_for_timeout(700)
    ok(len(falas) >= 1 and all('Ana' not in f for f in falas), f'{tag} despedida sem o nome na legenda ({len(falas)} falas)')
    pl = await fr.inner_text('#ov')
    ok('Ana, você conseguiu' in pl, f'{tag} placar chama pelo nome')
    await pg.wait_for_timeout(1500)
    await fr.evaluate("(()=>{var b=[...document.querySelectorAll('#ov .btn')].find(x=>x.offsetWidth);b&&b.click()})()")
    await pg.wait_for_timeout(3000)
    nm = await fr.evaluate("(document.querySelector('#certBox .nome')||{}).textContent")
    ok(nm == 'Ana Souza Lima', f'{tag} certificado com o nome da conta do site ({nm})')
    selo = await fr.evaluate("(document.querySelector('#certBox .selo')||{}).textContent")
    ok('AVANÇADO' in (selo or ''), f'{tag} nível Avançado com 1 projeto ({selo})')
    # botões do certificado
    for bid, esperado in [('cImg', 'png'), ('cPdf', 'pdf'), ('cSt', 'png')]:
        n0 = len(dls); await fr.click('#' + bid); await pg.wait_for_timeout(4000)
        ok(len(dls) > n0 and dls[-1].endswith(esperado), f'{tag} botão {bid} baixa {esperado} ({dls[n0:]})')
    n0 = len(dls); await fr.click('#cSh'); await pg.wait_for_timeout(4000)
    toast = await fr.evaluate("(document.querySelector('.toast')||{}).textContent||''")
    ok(len(dls) > n0 or 'copiad' in toast.lower(), f'{tag} Compartilhe funciona dentro do site ({dls[n0:]}, "{toast[:50]}")')
    for bid in ['cTx', 'cCp']:
        await fr.click('#' + bid); await pg.wait_for_timeout(700)
        toast = await fr.evaluate("(document.querySelector('.toast')||{}).textContent||''")
        ok('copiad' in toast.lower() or 'copie' in toast.lower(), f'{tag} botão {bid} copia ("{toast[:40]}")')
    np0 = len(pops); await fr.click('#cLi'); await pg.wait_for_timeout(2500)
    url = pops[-1].url if len(pops) > np0 else ''
    ok('linkedin.com' in url, f'{tag} LinkedIn abre em aba nova ({url[:60]})')
    for pp in pops[np0:]:
        try: await pp.close()
        except Exception: pass
    txt = await fr.inner_text('#ov')
    ok('Marque a @koraedutech' in txt, f'{tag} aviso "Marque a @koraedutech quando postar!"')
    await fr.click('#cOk'); await pg.wait_for_timeout(1500)
    pm = await fr.inner_text('#ov')
    ok('Missão Commit' in pm and 'Código Baobá' in pm, f'{tag} próxima missão sugere só cursos do site (Missão Commit e Código Baobá)')
    msgs = await pg.evaluate("window.__msgs.map(m=>m.tipo)")
    ok('concluido' in msgs, f'{tag} site recebe "concluido" ({sorted(set(msgs))})')
    # Comece este curso -> navega a aba do site
    await fr.click('[data-pm="0"]'); await pg.wait_for_timeout(2500)
    ok('/jogar/github' in pg.url, f'{tag} "Comece este curso" abre o curso na própria aba do site ({pg.url})')
    ok(not errs, f'{tag} sem erros no console {errs[:3]}')
    await b.close()

async def main():
    async with async_playwright() as p:
        for bn in ['chromium', 'webkit']:
            for w, h in [(390, 844), (1366, 768)]:
                try:
                    await run(p, bn, w, h)
                except Exception as e:
                    ok(False, f'[{bn} {w}x{h}] teste interrompido: {str(e)[:150]}')
    print(f'\n{len(OK)} OK, {len(FALHA)} falhas'); [print(' -', f) for f in FALHA]
asyncio.run(main())
print('tudo certo' if not FALHA else f'{len(FALHA)} falha(s)')
