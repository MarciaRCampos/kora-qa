#!/usr/bin/env python3
"""Varredura de botões: todas as telas, todos os botões.
Para cada tela (cada passo de cada capítulo, provas, resumos, mapa, início, abertura, janelas, projetos, Base rápida,
certificado, modo relâmpago, desafio), lista os botões visíveis e, um de cada vez, refaz a tela e clica de verdade.
Confere: o botão é clicável (não está coberto nem cortado), algo acontece depois do clique e não aparece erro.
Na profundidade 2, clica também nos botões novos que surgem depois do primeiro clique (ex.: opção de quiz → Próxima).
Em todas as telas: sem rolagem lateral, Voltar presente (ou Esc), botões grandes o bastante.
Uso: python3 qa/teste_botoes.py LARGURA ALTURA [profundidade] [--so-layout]"""
import json, sys, time
from playwright.sync_api import sync_playwright
import ambiente as A   # jogo (KORA_JOGO), servidor local e pasta de saída
W, H = int(sys.argv[1]), int(sys.argv[2])
PROF = int(sys.argv[3]) if len(sys.argv) > 3 and sys.argv[3].isdigit() else 1
SO_LAYOUT = '--so-layout' in sys.argv
import re
FILTRO = next((a.split('=',1)[1] for a in sys.argv if a.startswith('--filtro=')), None)
URL = A.URL
tag = f'{W}x{H}'
falhas, avisos = [], []
ok = lambda c, m: c or falhas.append(m)

NAVEGA = ['voltar', 'mapa', 'caderno', 'tela cheia', 'ajustes', 'conquistas', 'início', 'inicio']   # saem da tela: já varridas como telas próprias
RESET = r"""async (estado) => {
  try { if (FIM) fimFechar(); } catch(e) {}
  try { pararRelampago(); } catch(e) {}
  try { fecharModal(); } catch(e) {}
  try { calar(); } catch(e) {}
  if (CENA) { clearInterval(CENA.tm); CENA = null; }
  if (typeof R !== 'undefined' && R) { R.cancela++; if (R.timer) clearInterval(R.timer); }
  ABERTURA = false; $('#dialogo').hidden = true; $('#escolhas').innerHTML = '';
  document.querySelectorAll('#letreiro,#finale,.toast,#modal,#apagao,#app > .tela-cheia').forEach(e => e.remove());
  S = JSON.parse(estado); window.confirmaReset = 0; PORT_AVULSO = false; COMBO = 0;
  $('#painel').innerHTML = ''; $('#telas').innerHTML = ''; mostrarPainel(false);
}"""

LISTA = r"""() => {
  document.querySelectorAll('[data-qa]').forEach(e => e.removeAttribute('data-qa'));
  const raiz = document.querySelector('#finale') || document.querySelector('#modal') || document.querySelector('#apagao') || document;
  const out = [];
  raiz.querySelectorAll('button, [role=button], a[href], input[type=checkbox], input[type=range], select, #buzio').forEach(e => {
    const r = e.getBoundingClientRect(), st = getComputedStyle(e);
    if (r.width < 2 || r.height < 2 || st.visibility === 'hidden' || st.display === 'none' || e.disabled || e.closest('[hidden]')) return;
    if (+st.opacity === 0) return;
    out.push({lab: (e.innerText || e.getAttribute('aria-label') || e.title || e.value || e.id || '').trim().replace(/\s+/g, ' ').slice(0, 60), tag: e.tagName.toLowerCase(), tipo: e.type || ''});
    e.dataset.qa = out.length - 1; });
  return out;
}"""

ASSINATURA = r"""() => { const vis = e => e && e.offsetParent !== null; const pega = s => { const e = document.querySelector(s); return vis(e) ? e.innerText.slice(0, 4000) : ''; };
  return JSON.stringify([typeof TELA !== 'undefined' ? TELA : '', !!document.querySelector('#modal'), !!document.querySelector('#finale'), pega('#painel'), pega('#telas'), pega('#modal'),
   pega('#finale'), $('#escolhas').innerText, [...document.querySelectorAll('[aria-pressed]')].map(b => b.getAttribute('aria-pressed')).join(),
   S.musica, S.voz, S.blips, S.vel, S.reduz, S.trat, document.fullscreenElement ? 1 : 0, VOZ_EL.getAttribute('src'), window.speechSynthesis && speechSynthesis.speaking ? 1 : 0,
   document.querySelectorAll('.toast').length, CENA ? CENA.i : -9, $('#dialogo').hidden, document.querySelectorAll('[data-qa]').length,
   [...document.querySelectorAll('input,textarea')].map(i => i.value).join('|').slice(0, 500), JSON.stringify(S).length,
   (typeof R !== 'undefined' && R) ? JSON.stringify(R.prog || '').length : 0, document.querySelector('.cm-content, textarea') ? (document.querySelector('.cm-content, textarea').innerText || document.querySelector('textarea').value || '').length : 0]); }"""

LAYOUT = r"""() => {
  const res = {lateral: document.documentElement.scrollWidth > innerWidth + 1 || document.body.scrollWidth > innerWidth + 1, ruins: [], pequenos: [], voltar: false};
  res.voltar = [...document.querySelectorAll('button')].some(b => b.offsetParent !== null && /voltar|←/i.test((b.innerText || '') + (b.getAttribute('aria-label') || '')));
  document.querySelectorAll('[data-qa]').forEach(e => {
    e.scrollIntoView({block: 'center', inline: 'nearest'});
    const r = e.getBoundingClientRect();
    const lab = (e.innerText || e.getAttribute('aria-label') || e.id || '').trim().slice(0, 40);
    if (r.left < -1 || r.right > innerWidth + 1) res.ruins.push(lab + ' (cortado na lateral)');
    else { const x = Math.min(innerWidth - 2, Math.max(1, r.left + r.width / 2)), y = Math.min(innerHeight - 2, Math.max(1, r.top + Math.min(r.height / 2, 20)));
      const el = document.elementFromPoint(x, y); if (!el || !(el === e || e.contains(el) || el.contains(e))) res.ruins.push(lab + ' (coberto por ' + (el ? (el.id || el.className || el.tagName) : 'nada') + ')'); }
    if (e.tagName === 'BUTTON' && (r.height < 32 || r.width < 32) && e.id !== 'buzio') res.pequenos.push(lab + ` ${Math.round(r.width)}×${Math.round(r.height)}`);
  });
  return res;
}"""

def estado_base():
    return {'nome': 'Ana', 'trat': 'ela', 'cap': 9, 'passo': 0, 'feitos': {str(i): True for i in range(15)}, 'est': {}, 'buzios': [], 'progs': {}, 'codigos': {},
            'okex': {}, 'port': {'atual': None, 'etapa': 0, 'codigo': '', 'feitos': [], 'entregas': {}, 'gh': {}}, 'prova': {}, 'musica': True, 'vol': .6,
            'voz': True, 'blips': True, 'vel': 2, 'iniciado': True, 'pontos': 50, 'conq': [], 'dias': {'ult': '', 'seq': 0, 'max': 0}, 'combMax': 0, 'relamp': {'melhor': 0, 'vezes': 0}}

def main():
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
        ctx = b.new_context(viewport={'width': W, 'height': H}, accept_downloads=True, permissions=['clipboard-read', 'clipboard-write'])
        ctx.route('**/*', lambda r: r.abort() if any(h in r.request.url for h in ['koraedutech.com.br', 'linkedin.com', 'wa.me', 'twitter.com', 'x.com/', 'facebook.com', 'instagram.com', 'github.com']) else r.continue_())
        pg = ctx.new_page(); errs = []; extra = {'dl': 0, 'pop': 0}
        pg.on('pageerror', lambda e: errs.append(str(e)[:160]))
        pg.on('console', lambda m: m.type == 'error' and 'Failed to load resource' not in m.text and 'net::ERR' not in m.text and errs.append(m.text[:160]))
        pg.on('download', lambda d: extra.__setitem__('dl', extra['dl'] + 1))
        ctx.on('page', lambda np: (extra.__setitem__('pop', extra['pop'] + 1), np.close()) if np != pg else None)
        pg.on('dialog', lambda d: d.accept())

        def carregar():
            pg.goto(URL); pg.wait_for_timeout(1200)
            pg.evaluate("localStorage.setItem(ABERTURA_CHAVE,'1')")
            pg.evaluate("PY.iniciar()")
            pg.wait_for_function("PY.estado==='pronto'||PY.estado==='falhou'", timeout=120000)
        carregar()
        base = json.dumps(estado_base())
        novo = json.dumps({**estado_base(), 'cap': 0, 'feitos': {}, 'iniciado': False, 'pontos': 0})
        passos = pg.evaluate("CAPS.map((C,ci)=>C.passos.map((p,si)=>({ci,si,t:p.t,esc:!!(p.falas||[]).some(f=>(f[2]||{}).escolhas)}))).flat()")
        telas = []
        for x in passos:
            telas.append((f"cap {x['ci']} passo {x['si']} ({x['t']})", base, f"$('#hud').hidden=false; irPasso({x['ci']},{x['si']})", 900 if x['t'] == 'cena' else 500))
            if x['esc']:
                telas.append((f"cap {x['ci']} passo {x['si']} (escolha)", base,
                    f"$('#hud').hidden=false; irPasso({x['ci']},{x['si']}); await new Promise(r=>setTimeout(r,450)); for(let g=0;g<200&&CENA&&!CENA.esp;g++){{ if(CENA.dig) completar(); else avancar(); await new Promise(r=>setTimeout(r,10)); }} if(CENA&&CENA.dig) completar();", 400))
        for ci in pg.evaluate("Object.keys(PROVAS).map(Number)"):
            telas.append((f'prova rápida cap {ci}', base, f"$('#hud').hidden=false; S.cap={ci}; telaProva({ci})", 400))
            telas.append((f'prova rápida cap {ci} (questão)', base, f"$('#hud').hidden=false; S.cap={ci}; telaProva({ci}); $('#pvfazer').click()", 400))
        for ci in pg.evaluate("Object.keys(RESUMO).map(Number)"):
            telas.append((f'resumo cap {ci}', base, f"$('#hud').hidden=false; S.cap={ci}; concluirCap({ci})", 400))
        telas += [
            ('início (novo)', novo, "irInicio()", 400), ('início (com progresso)', base, "irInicio()", 400),
            ('abertura (portão)', novo, "mostrarAbertura()", 400), ('abertura (passando)', novo, "iniciarAbertura()", 1200),
            ('mapa', base, "abrirMapa()", 600), ('mapa (meio do curso)', json.dumps({**estado_base(), 'cap': 4, 'feitos': {str(i): True for i in range(4)}}), "abrirMapa()", 600),
            ('ajustes', base, "abrirMapa(); abrirAjustes()", 400), ('créditos', base, "abrirMapa(); abrirCreditos()", 400),
            ('caderno', base, "abrirMapa(); abrirCaderno()", 400), ('conquistas', base, "abrirMapa(); abrirConquistas()", 400),
            ('código de desafio', base, "abrirMapa(); abrirCodigoDesafio()", 400), ('modo relâmpago', base, "abrirRelampago()", 400),
            ('modo relâmpago (jogando)', base, "abrirRelampago(); $('#rlok').click()", 400),
            ('projetos (escolha)', base, "abrirPortfolio(1)", 500),
        ]
        for k, n in pg.evaluate("Object.entries(PROJ).map(([k,P])=>[k,(P.etapas||P.ex||[]).length])"):
            for e in range(n):
                st = {**estado_base(), 'port': {'atual': k, 'etapa': e, 'codigo': '', 'feitos': [], 'entregas': {}, 'gh': {}}}
                if k == 'vendas': st['feitos'] = {str(i): True for i in range(10)}; st['cap'] = 9
                telas.append((f'projeto {k} etapa {e + 1}', json.dumps(st), "abrirPortfolio(1)", 600))
            stg = {**estado_base(), 'port': {'atual': k, 'etapa': n, 'codigo': '', 'feitos': [], 'entregas': {}, 'gh': {}}}
            telas.append((f'projeto {k} (publicar no GitHub)', json.dumps(stg), "abrirPortfolio(1)", 600))
        telas.append(('Base rápida', json.dumps({**estado_base(), 'feitos': {str(i): True for i in range(10)}, 'cap': 9}), "abrirPortfolio(1); renderBase('dic',()=>renderPortfolio())", 500))
        for niv, st in [('sem certificado', {**estado_base(), 'feitos': {}, 'cap': 2}), ('básico', {**estado_base(), 'feitos': {str(i): True for i in range(10)}}),
                        ('intermediário', estado_base()), ('avançado', {**estado_base(), 'port': {'atual': None, 'etapa': 0, 'codigo': '', 'feitos': ['frete'], 'entregas': {}, 'gh': {'frete': 'https://github.com/ana/frete'}}}),
                        ('portfólio completo', {**estado_base(), 'port': {'atual': None, 'etapa': 0, 'codigo': '', 'feitos': ['frete', 'vendas', 'estoque'], 'entregas': {}, 'gh': {}}})]:
            telas.append((f'certificado ({niv})', json.dumps(st), "abrirCertificado()", 1800))

        total_cliques = 0; sem_efeito = []
        if FILTRO: telas = [t for t in telas if re.search(FILTRO, t[0])]
        for nome, est, js, espera in telas:
            def montar():
                if not pg.url.startswith(URL): carregar()
                pg.evaluate(RESET, est)
                pg.evaluate(f"async () => {{ {js} }}")
                pg.wait_for_timeout(espera)
            try: montar()
            except Exception as e: falhas.append(f'[{tag}] {nome}: a tela não abriu ({str(e)[:100]})'); errs.clear(); continue
            if errs: falhas.append(f'[{tag}] {nome}: erro ao abrir: {errs[:2]}'); errs.clear()
            print(f'[{tag}] {nome}', flush=True)
            json.dump({'falhas': falhas, 'avisos': avisos, 'sem_efeito': sem_efeito, 'ate': nome}, open(A.SAIDA / f'botoes_{tag}_parcial.json', 'w'), ensure_ascii=False)
            bts = pg.evaluate(LISTA)
            lay = pg.evaluate(LAYOUT)
            ok(not lay['lateral'], f'[{tag}] {nome}: rolagem lateral')
            for r in lay['ruins']: falhas.append(f'[{tag}] {nome}: botão {r}')
            for r in lay['pequenos']: avisos.append(f'[{tag}] {nome}: botão pequeno {r}')
            semvolta = not lay['voltar'] and not any(s in nome for s in ['início', 'abertura', 'cena', 'escolha'])
            if semvolta and not pg.evaluate("!document.querySelector('#hud').hidden&&!!document.querySelector('.bvoltar')"): falhas.append(f'[{tag}] {nome}: sem botão Voltar')
            if SO_LAYOUT: continue
            for i, bt in enumerate(bts):
                rota = [i]
                fila = [rota]
                while fila:
                    rota = fila.pop(0)
                    try:
                        montar()
                        labs = None
                        for j, idx in enumerate(rota):
                            atuais = pg.evaluate(LISTA)
                            if idx >= len(atuais): raise RuntimeError('o botão sumiu ao refazer a tela')
                            alvo = atuais[idx]
                            antes = pg.evaluate(ASSINATURA); d0, p0 = extra['dl'], extra['pop']
                            loc = pg.locator(f'[data-qa="{idx}"]')
                            if alvo['tipo'] == 'range': loc.fill('0.3')
                            elif alvo['tag'] == 'select': loc.select_option(index=0)
                            else: loc.click(timeout=4000)
                            lab = alvo['lab'].lower()
                            pg.wait_for_timeout(2500 if any(s in lab for s in ['execut', 'testar', 'teste', 'rodar', 'pdf', 'imagem', 'baixe', 'story', 'compartilhe']) else 650)
                            total_cliques += 1
                            if not pg.url.startswith(URL): carregar(); break   # abriu o site (navegação esperada)
                            depois = pg.evaluate(ASSINATURA)
                            mudou = antes != depois or extra['dl'] > d0 or extra['pop'] > p0
                            caminho = ' → '.join(x['lab'] for x in ([alvo] if labs is None else labs + [alvo]))
                            if not mudou: sem_efeito.append(f'[{tag}] {nome}: {caminho}')
                            if errs: falhas.append(f'[{tag}] {nome}: {caminho}: erro {errs[:2]}'); errs.clear()
                            labs = (labs or []) + [alvo]
                            if j == len(rota) - 1 and len(rota) < PROF and mudou and not any(s in bt['lab'].lower() for s in NAVEGA) and not pg.evaluate("!!document.querySelector('#finale')&&false"):
                                novos = pg.evaluate(LISTA); velhos = {x['lab'] for x in bts}
                                for k2, nb in enumerate(novos):
                                    if nb['lab'] not in velhos and not any(s in nb['lab'].lower() for s in ['voltar', 'mapa', 'caderno', 'tela cheia', 'ajustes', 'conquistas']):
                                        fila.append(rota + [k2])
                    except Exception as e:
                        falhas.append(f'[{tag}] {nome}: botão "{bt["lab"]}" (rota {rota}): {str(e).splitlines()[0][:140]}'); errs.clear()
                        try: carregar()
                        except Exception: pass
        b.close()
    print(f'{tag}: {len(telas)} telas · {total_cliques} cliques')
    json.dump({'falhas': falhas, 'avisos': avisos, 'sem_efeito': sem_efeito}, open(A.SAIDA / f'botoes_{tag}_p{PROF}{"_l" if SO_LAYOUT else ""}{"_f" if FILTRO else ""}.json', 'w'), ensure_ascii=False, indent=1)
    for s in sem_efeito: print('… sem efeito visível:', s)
    for a in sorted(set(avisos))[:60]: print('⚠️ ', a)
    print('\n'.join(falhas) or 'tudo certo')

main()
