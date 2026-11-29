"""Sair da aula guiada no meio da digitação (Esc e Voltar) não pode deixar erro no console.

Em 29/11/2026 o kora-qa achou: com o texto da aula guiada ainda sendo digitado, Esc ou Voltar fechavam a tela,
mas a digitação continuava por baixo e dava erro no console ("Cannot set properties of null").
Este teste abre cada aula guiada, sai no meio da digitação (uma vez com Esc, outra com o botão Voltar)
e confere que o console fica limpo e o aluno volta ao diário.
"""
import asyncio
from playwright.async_api import async_playwright
from ambiente import URL, site

TAMANHOS = [(1366, 768), (390, 844)]
FALHA, OK = [], []
def ok(c, m): (OK if c else FALHA).append(m); print(('OK   ' if c else 'FALHA ') + m)

# capítulo → passo onde a aula guiada entra (o mesmo de teste_guia_tela.py)
GUIAS = [(2, 2), (3, 4), (4, 8), (5, 2), (8, 2), (9, 3), (10, 5), (11, 2), (14, 3), (15, 2), (16, 5)]

async def abre_guia(pg, cap, passo):
    """Abre o capítulo direto no passo da aula guiada, como quem retoma de onde parou."""
    proj = 'padaria' if cap < 7 else ('loja' if cap < 13 else 'ong')
    await pg.evaluate(f"() => {{ var S = __pulsar.state(); S.rm = false; S.project = '{proj}'; S.cur = {{ch: {cap}, step: {passo}}}; __pulsar.runChapter({cap}); }}")
    for _ in range(40):
        await pg.wait_for_timeout(25)
        if await pg.evaluate("!!document.getElementById('gTxt')"):
            return True
    return False

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=['--mute-audio'])
        for w, h in TAMANHOS:
            pg = await b.new_page(viewport={'width': w, 'height': h}); erros = []
            pg.on('pageerror', lambda e: erros.append(str(e)[:150]))
            pg.on('console', lambda m: erros.append('console: ' + m.text[:150]) if m.type == 'error' else None)
            await pg.add_init_script("try{localStorage.setItem('mg_pulsar_abertura_v1','1')}catch(e){};" + site())
            await pg.goto(URL); await pg.wait_for_timeout(1500)
            await pg.evaluate("__KORA_QA__.progressoCompleto()")
            n = await pg.evaluate("Object.keys(__pulsar.GUIAS).length")
            ok(n == len(GUIAS), f'[{w}x{h}] a lista do teste cobre as {n} aulas guiadas do jogo')
            for cap, passo in GUIAS:
                for jeito in ('Esc', 'Voltar'):
                    erros.clear()
                    achou = await abre_guia(pg, cap, passo)
                    if not achou:
                        ok(False, f'[{w}x{h}] cap {cap}: a aula guiada não abriu'); break
                    # espera a digitação começar (com voz, ela pode esperar o áudio carregar) e sai logo no começo dela
                    digitando = await pg.evaluate("""() => new Promise(r => { let a = -1, n = 0;
                        const iv = setInterval(() => { const t = document.getElementById('gTxt'); const l = t ? t.textContent.length : -1;
                          if (a > 0 && l > a) { clearInterval(iv); r(true); } a = l; if (++n > 150) { clearInterval(iv); r(false); } }, 20); })""")
                    if jeito == 'Esc':
                        await pg.keyboard.press('Escape')
                    else:
                        await pg.click('#ovBack')
                    await pg.wait_for_timeout(1500)   # tempo de sobra para a digitação terminar, se continuasse
                    # ao voltar ao diário, o jogo às vezes abre um evento surpresa (sorteado): também é o caminho certo
                    tela = await pg.evaluate("(() => { const t = document.querySelector('.screen.on')?.id; return /EVENTO SURPRESA/i.test(document.getElementById('ov').innerText || '') ? 'map' : t; })()")
                    ok(digitando and not erros and tela == 'map',
                       f'[{w}x{h}] cap {cap}: {jeito} no meio da digitação → diário, console limpo'
                       + ('' if digitando else ' (saiu tarde: o texto já tinha terminado)')
                       + (f' — tela {tela}' if tela != 'map' else '') + (f' — {erros[:2]}' if erros else ''))
            await pg.close()
        await b.close()

asyncio.run(main())
print(f'\n{len(OK)} OK, {len(FALHA)} falhas')
print('tudo certo' if not FALHA else f'{len(FALHA)} falha(s)')
