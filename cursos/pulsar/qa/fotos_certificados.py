"""Fotos do certificado nos níveis que o Pulsar emite (Avançado e Portfólio completo, lidos de
__KORA_QA__.niveisCertificado()) × 4 tamanhos de tela, para a Márcia conferir (não aprova nada). Dados de teste do painel (__KORA_QA__.certificado): nome "Nome de Teste", projetos
fictícios (2 no Avançado, 3 no Portfólio completo). Mesmo palco do passo de certificado do kora-qa.
Uso: KORA_JOGO=<html> python3 qa/fotos_certificados.py   → SAIDA/certificados/
"""
from playwright.sync_api import sync_playwright
from ambiente import URL, SAIDA, site
TAMANHOS = [(1366, 768), (390, 844), (844, 390), (740, 360)]
DEST = SAIDA / 'certificados'; DEST.mkdir(parents=True, exist_ok=True)
erros = []
NIVEIS = []
with sync_playwright() as p:
    b = p.chromium.launch(args=['--mute-audio'])
    for w, h in TAMANHOS:
        pg = b.new_page(viewport={'width': w, 'height': h})
        pg.on('pageerror', lambda e: erros.append(str(e)[:150]))
        pg.add_init_script("try{localStorage.setItem('mg_pulsar_abertura_v1','1')}catch(e){};" + site())
        pg.goto(URL); pg.wait_for_timeout(1500)
        NIVEIS[:] = pg.evaluate('__KORA_QA__.niveisCertificado()')
        pg.evaluate("() => { __KORA_QA__.progressoCompleto(); __KORA_QA__.irPara('certificado'); }"); pg.wait_for_timeout(1500)
        for n in NIVEIS:
            pg.evaluate("""n => { const box = document.querySelector('[data-kora-qa="certificado"]') || document.getElementById('certBox') || document.body;
              document.getElementById('kqaPalco')?.remove(); box.innerHTML = '';
              const el = __KORA_QA__.certificado(n); el.id = 'kqaCert'; box.append(el); if (typeof kcAjusta === 'function') kcAjusta();
              const r = el.getBoundingClientRect(); const palco = document.createElement('div'); palco.id = 'kqaPalco';
              palco.style.cssText = `position:absolute;left:${r.left + scrollX}px;top:${(r.top % 1) + scrollY}px;width:${r.width}px;z-index:2147483647;margin:0;padding:0`;
              document.body.append(palco); palco.append(el); if (typeof kcAjusta === 'function') kcAjusta(); }""", n)
            pg.wait_for_timeout(500)
            c = pg.locator('#kqaCert'); c.scroll_into_view_if_needed()
            c.screenshot(path=str(DEST / f'certificado_{n}_{w}x{h}.png'), animations='disabled')
            info = pg.evaluate("() => { const e = document.getElementById('kqaCert'); return [e.scrollWidth > e.clientWidth + 1, e.querySelector('.selo')?.textContent || '']; }")
            if info[0]: erros.append(f'{n} {w}x{h}: conteúdo mais largo que o certificado')
        pg.close()
    b.close()
print(f'{len(NIVEIS) * len(TAMANHOS)} fotos em {DEST}')
for e in erros: print('ERRO', e)
print('tudo certo' if not erros else f'{len(erros)} erro(s)')
