"""Passos dos cenários do kora-qa.

Os passos só falam com o jogo pelo painel window.__KORA_QA__ (ver CONTRATO.md).
Nada aqui conhece os nomes internos de um curso.
"""
import os, re, io, json
from pathlib import Path
import pytest
from pytest_bdd import given, when, then, parsers
from playwright.sync_api import sync_playwright

RAIZ = Path(__file__).resolve().parent.parent
JOGO = Path(os.environ.get('KORA_JOGO', '')).resolve()
REFS = Path(os.environ.get('KORA_REFS') or RAIZ / 'referencias')
SAIDA = Path(os.environ.get('KORA_SAIDA') or RAIZ / 'saida')
AXE = (RAIZ / 'vendor' / 'axe.min.js').read_text(encoding='utf-8')
AMBIENTE = os.environ.get('KORA_AMBIENTE') or ('github' if os.environ.get('GITHUB_ACTIONS') else 'local')

# telas que um teste não abre: o final dispara vídeo e envio de "concluído" ao site
PULAR_TELAS = {'final'}


@pytest.fixture(scope='session')
def navegador():
    if not JOGO.is_file():
        pytest.exit(f'Jogo não encontrado: defina KORA_JOGO (recebido: {JOGO})', 2)
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=['--mute-audio', '--autoplay-policy=no-user-gesture-required'])
        yield b
        b.close()


@pytest.fixture
def ctx():
    return {'erros': []}


def _abrir(navegador, ctx, largura=1366, altura=768, completo=False):
    c = navegador.new_context(viewport={'width': largura, 'height': altura})
    pg = c.new_page()
    pg.on('pageerror', lambda e: ctx['erros'].append(str(e)[:200]))
    pg.on('console', lambda m: ctx['erros'].append('console: ' + m.text[:200])
          if m.type == 'error' and 'favicon' not in m.text
          and 'ERR_' not in m.text  # recursos de CDN bloqueados no ambiente de teste
          else None)
    pg.goto(JOGO.as_uri())
    pg.wait_for_timeout(1000)
    if not pg.evaluate('() => !!window.__KORA_QA__'):
        pytest.fail('O curso não tem o painel window.__KORA_QA__ (ver CONTRATO.md)')
    if completo:
        pg.evaluate('() => __KORA_QA__.progressoCompleto()')
    ctx.update(pagina=pg, contexto=c, tamanho=(largura, altura))
    return pg


def _tam(t):
    w, h = t.split('x'); return int(w), int(h)


@pytest.fixture(autouse=True)
def _fecha(ctx):
    yield
    if 'contexto' in ctx: ctx['contexto'].close()


# ── Dado ──────────────────────────────────────────────────────────────────────
@given('que o curso foi aberto no navegador')
def aberto(navegador, ctx): _abrir(navegador, ctx)

@given('que o curso foi aberto com o progresso completo')
def aberto_completo(navegador, ctx): _abrir(navegador, ctx, completo=True)

@given(parsers.parse('que o curso foi aberto com o progresso completo na tela {tamanho}'))
def aberto_completo_tam(navegador, ctx, tamanho): _abrir(navegador, ctx, *_tam(tamanho), completo=True)

@given('o código do curso')
def codigo(ctx): ctx['codigo'] = JOGO.read_text(encoding='utf-8')


# ── Quando ────────────────────────────────────────────────────────────────────
def _telas(pg):
    return set(pg.evaluate('() => __KORA_QA__.telas().map(t => t.id)'))

EXCECOES = json.loads(os.environ.get('KORA_EXCECOES') or '{}')   # "excecoes" do kora-qa.json do curso

def _exige_entrevista(pg):
    # curso sem entrevista por decisão da Márcia (ex.: QueryZero grátis) não lista a tela,
    # e a exceção precisa estar escrita no kora-qa.json, com o motivo
    if 'entrevista' not in _telas(pg):
        motivo = EXCECOES.get('entrevista')
        if not motivo:
            pytest.fail('O painel não lista a entrevista e o kora-qa.json do curso não registra a exceção '
                        '("excecoes": {"entrevista": "<motivo>"})')
        pytest.skip(f'Não se aplica: o curso não tem entrevista simulada — {motivo}')

def _abre_pergunta_entrevista(pg):
    # o painel pode abrir direto a primeira pergunta; senão, passa pelo cartão de aviso
    if 'entrevista:pergunta' in _telas(pg):
        pg.evaluate("() => __KORA_QA__.irPara('entrevista:pergunta')"); pg.wait_for_timeout(300)
        return
    pg.evaluate("() => __KORA_QA__.irPara('entrevista')"); pg.wait_for_timeout(250)
    pg.evaluate("() => { const b = document.querySelector('#next:not(.hide)'); if (b) b.click(); }")
    pg.wait_for_timeout(250)

@when('o aluno abre a entrevista')
def abre_entrevista(ctx):
    pg = ctx['pagina']; _exige_entrevista(pg)
    pg.evaluate("() => __KORA_QA__.irPara('entrevista')"); pg.wait_for_timeout(600)

@when(parsers.parse('o aluno abre a tela "{tela}"'))
def abre_tela(ctx, tela):
    pg = ctx['pagina']; pg.evaluate('t => __KORA_QA__.irPara(t)', tela); pg.wait_for_timeout(900)

@when(parsers.parse('o aluno abre a mesma pergunta {n:d} vezes'))
def mesma_pergunta(ctx, n):
    pg = ctx['pagina']; _exige_entrevista(pg)
    ordens = []
    for _ in range(n):
        _abre_pergunta_entrevista(pg)
        ordens.append(tuple(pg.evaluate('() => __KORA_QA__.opcoesNaTela()')))
    ctx['ordens'] = ordens

@when(parsers.parse('o aluno abre o modo relâmpago {n:d} vezes'))
def relampago_n(ctx, n):
    pg = ctx['pagina']; ordens = []
    if 'relampago' not in _telas(pg):
        pytest.skip('Não se aplica: o curso não tem modo relâmpago')
    for _ in range(n):
        pg.evaluate("() => __KORA_QA__.irPara('relampago')"); pg.wait_for_timeout(400)
        ordens.append(tuple(pg.evaluate('() => __KORA_QA__.opcoesNaTela()')))
    pg.evaluate("() => __KORA_QA__.irPara('menu')")
    if not any(ordens):
        # ex.: no QueryZero o relâmpago é escrever SQL com tempo, sem alternativas
        pytest.skip('Não se aplica: o modo relâmpago deste curso não tem alternativas')
    ctx['ordens'] = ordens

@when('o aluno passa por todas as telas do curso')
def todas_telas(ctx):
    pg = ctx['pagina']; telas = pg.evaluate('() => __KORA_QA__.telas().map(t => t.id)')
    res = []
    for t in telas:
        if t in PULAR_TELAS: continue
        pg.evaluate('t => __KORA_QA__.irPara(t)', t); pg.wait_for_timeout(500)
        res.append(dict(tela=t, **pg.evaluate("""() => {
          const de = document.documentElement;
          const lateral = de.scrollWidth - de.clientWidth;
          const pequenos = [...document.querySelectorAll('button, [role=button]')].filter(b => {
            const r = b.getBoundingClientRect(), s = getComputedStyle(b);
            return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && (r.width < 32 || r.height < 32);
          }).map(b => (b.id || b.className || b.textContent).toString().trim().slice(0, 30));
          return {lateral, pequenos};
        }""")))
    ctx['telas'] = res

@when('a página é recarregada')
def recarrega(ctx):
    pg = ctx['pagina']; pg.reload(); pg.wait_for_timeout(1000)

@when(parsers.parse('o jogo toca {n:d} falas seguidas'))
def toca_falas(ctx, n):
    ctx['players'] = ctx['pagina'].evaluate("""async n => {
      let criados = 0; const Orig = window.Audio;
      window.Audio = function(...a){ criados++; return new Orig(...a); };
      const antes = document.querySelectorAll('audio').length;
      for (const k of __KORA_QA__.falas().slice(0, n)){ __KORA_QA__.tocar(k); await new Promise(r => setTimeout(r, 150)); }
      window.Audio = Orig;
      return criados + document.querySelectorAll('audio').length - antes;
    }""", n)

# Botões que só revelam algo na mesma tela ("Ver a resposta", "Dica") têm a marca
# data-kora-qa="revela". Os lugares vêm de revelacoes(); as telas de telas() também
# são varridas, caso tenham um botão desses logo de cara.
REVELA = '[data-kora-qa="revela"]'

@when('o aluno toca em cada botão de revelar do curso')
def revela_tudo(ctx):
    pg = ctx['pagina']
    tem = pg.evaluate("() => typeof __KORA_QA__.falasTocadas === 'function'")
    if not tem:
        pytest.skip('Esperando o curso: falta falasTocadas() no painel (CONTRATO.md, "Cada fala toca uma vez")')
    lugares = pg.evaluate("() => typeof __KORA_QA__.revelacoes === 'function' ? __KORA_QA__.revelacoes().map(r => r.id) : []")
    lugares += [t for t in pg.evaluate('() => __KORA_QA__.telas().map(t => t.id)') if t not in PULAR_TELAS]
    vistos, repetidas = 0, []
    for lugar in lugares:
        pg.evaluate('t => __KORA_QA__.irPara(t)', lugar); pg.wait_for_timeout(450)
        for _ in range(5):                       # pode haver mais de um botão (dica, depois resposta)
            bt = pg.locator(REVELA + ':visible')
            if not bt.count(): break
            antes = pg.evaluate('() => __KORA_QA__.falasTocadas()')
            bt.first.click(); pg.wait_for_timeout(350); vistos += 1
            novas = pg.evaluate('() => __KORA_QA__.falasTocadas()')[len(antes):]
            if antes and antes[-1] in novas:
                repetidas.append(f'{lugar}: "{str(antes[-1])[:60]}"')
    if not vistos:
        pytest.skip('Não se aplica: o curso não tem botão de revelar (marca data-kora-qa="revela")')
    ctx['revela'] = {'vistos': vistos, 'repetidas': repetidas}

@when('cada nível de certificado do curso é gerado')
def gera_certificados(ctx):
    pg = ctx['pagina']
    pg.evaluate("() => __KORA_QA__.irPara('certificado')"); pg.wait_for_timeout(1500)
    imgs, geo = {}, {}
    for niv in pg.evaluate('() => __KORA_QA__.niveisCertificado()'):
        # o certificado vai para um palco fora de qualquer área que rola, com a mesma largura
        # que o jogo dá a ele: no celular deitado a área do certificado é mais baixa que ele
        # e a foto saía cortada
        pg.evaluate("""n => { const box = document.querySelector('[data-kora-qa="certificado"]') || document.getElementById('certBox') || document.body;
          document.getElementById('kqaPalco')?.remove();
          box.innerHTML = ''; const el = __KORA_QA__.certificado(n); el.id = 'kqaCert'; box.append(el);
          if (typeof kcAjusta === 'function') kcAjusta();
          const r = el.getBoundingClientRect();                   // largura e posição exatas que o jogo dá
          const palco = document.createElement('div'); palco.id = 'kqaPalco';
          palco.style.cssText = `position:absolute;left:${r.left + scrollX}px;top:${(r.top % 1) + scrollY}px;width:${r.width}px;z-index:2147483647;margin:0;padding:0`;
          document.body.append(palco); palco.append(el);
          if (typeof kcAjusta === 'function') kcAjusta(); }""", niv)
        # foto só depois de as fontes e imagens do certificado carregarem: antes disso a
        # foto oscilava perto do limite (Missão Commit, 29/11: 169 pontos contra 162)
        pg.evaluate("""async () => { await document.fonts.ready;
          await Promise.all([...document.querySelectorAll('#kqaCert img')].map(i => i.complete ? 0 :
            new Promise(r => { i.onload = i.onerror = r; })));
          await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))); }""")
        pg.wait_for_timeout(200)
        cert = pg.locator('#kqaCert')
        cert.scroll_into_view_if_needed()
        geo.setdefault(niv, pg.evaluate(GEOMETRIA))
        imgs[niv] = cert.screenshot(animations='disabled',
            mask=[pg.locator('#kqaCert .meta'), pg.locator('#kqaCert .verif')])
    ctx['certificados'] = imgs
    ctx['geometria'] = geo


@given('o dicionário do curso')
def dicionario(ctx):
    pg = ctx['pagina']
    if not pg.evaluate("() => typeof __KORA_QA__.dicionario === 'function'"):
        pytest.fail('O painel não tem dicionario() (regra dos três nomes, CONTRATO.md)')
    ctx['dic'] = pg.evaluate('() => __KORA_QA__.dicionario()')
    ctx['textos'] = pg.evaluate('() => __KORA_QA__.textosEmOrdem()')


# Caixas das partes do certificado (classes do claude/certificado-template.md, obrigatório
# em todos os cursos). Mede o que transborda da moldura ou encosta em outra parte.
GEOMETRIA = """() => { const c = document.getElementById('kqaCert'); const r = e => e && e.getBoundingClientRect();
  const fr = r(c.querySelector('.frame')); const q = s => [...c.querySelectorAll(s)];
  const partes = ['.logo','.kicker','.nome','.curso','.meta','.bloco','.ass .sig','.ass .linha','.verif','.livre']
    .flatMap(s => q(s).map((e, i) => ({s: s + (i ? '#' + i : ''), b: r(e)})));
  // .livre ocupa a largura toda com o texto centralizado: dela só conta a altura
  const fora = partes.filter(p => p.b.width && (p.b.top < fr.top - 1 || p.b.bottom > fr.bottom + 1 ||
    (p.s !== '.livre' && (p.b.left < fr.left - 1 || p.b.right > fr.right + 1)))).map(p => p.s);
  const toca = (a, b) => a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom;
  const sobre = [];
  for (let i = 0; i < partes.length; i++) for (let j = i + 1; j < partes.length; j++) {
    const a = partes[i], b = partes[j];
    // .livre fica centralizada: só encosta se cruzar a faixa do meio, onde está o texto
    const meio = x => x.s === '.livre' ? {left: x.b.left + x.b.width * 0.3, right: x.b.right - x.b.width * 0.3, top: x.b.top, bottom: x.b.bottom} : x.b;
    if (a.b.width && b.b.width && toca(meio(a), meio(b)) && !(a.s.startsWith('.ass') && b.s.startsWith('.ass')))
      sobre.push(a.s + ' × ' + b.s); }
  return {fora, sobre}; }"""


# ── Então ─────────────────────────────────────────────────────────────────────
@then('não há erro no console')
def sem_erro(ctx):
    assert not ctx['erros'], 'Erros no console:\n' + '\n'.join(ctx['erros'][:8])

@then(parsers.parse('a chave do progresso segue o padrão "{padrao}"'))
def chave(ctx, padrao):
    k = ctx['pagina'].evaluate('() => __KORA_QA__.chave')
    assert re.fullmatch(r'mg_[a-z0-9_]+_v\d+', k), f'Chave fora do padrão: {k}'

@then('toda pergunta tem pelo menos 2 alternativas')
def min2(ctx):
    ps = ctx['pagina'].evaluate('() => __KORA_QA__.perguntas()'); ctx['perguntas'] = ps
    ruins = [p['origem'] for p in ps if len(p['opcoes']) < 2]
    assert not ruins, f'Perguntas com menos de 2 alternativas: {ruins}'

@then('toda pergunta tem exatamente 1 alternativa certa')
def uma_certa(ctx):
    ps = ctx.get('perguntas') or ctx['pagina'].evaluate('() => __KORA_QA__.perguntas()')
    ruins = [p['origem'] for p in ps if not (0 <= p['certa'] < len(p['opcoes']))]
    assert not ruins, f'Perguntas sem alternativa certa válida: {ruins}'

@then('a logo da Kora está embutida como data URI')
def logo(ctx):
    assert re.search(r'data:image/(png|svg\+xml|webp|jpeg);base64,', ctx['codigo']), 'Nenhuma imagem embutida como data URI'

@then(parsers.parse('nenhum link aponta para "{dominio}"'))
def sem_dominio(ctx, dominio):
    # só links de verdade (href, window.open, location): o domínio pode aparecer no conteúdo de uma aula
    d = re.escape(dominio)
    padroes = [r'href\s*=\s*["\'][^"\']*' + d + r'[^"\']*', r'\.open\(\s*["\'`][^"\'`]*' + d + r'[^"\'`]*',
               r'location(?:\.href)?\s*=\s*["\'`][^"\'`]*' + d + r'[^"\'`]*']
    achados = sorted({m for p in padroes for m in re.findall(p, ctx['codigo'])})
    assert not achados, f'Links para {dominio}: {achados[:5]}'

@then('a ordem das alternativas na tela não é sempre a original')
def nao_original(ctx):
    ordens = [o for o in ctx['ordens'] if o]
    assert ordens, 'Nenhuma alternativa apareceu na tela'
    originais = [o for o in ordens if list(o) == sorted(o)]
    assert len(originais) < len(ordens), f'As {len(ordens)} perguntas apareceram todas na ordem original'

@then('a ordem das alternativas na tela muda pelo menos uma vez')
def ordem_muda(ctx):
    ordens = [o for o in ctx['ordens'] if o]
    assert ordens, 'Nenhuma alternativa apareceu na tela'
    assert len(set(ordens)) > 1, f'A ordem foi sempre a mesma em {len(ordens)} aberturas: {ordens[0]}'

@then(parsers.parse('a tela mostra "{texto}"'))
def mostra(ctx, texto):
    # o texto renderizado vem com o text-transform do CSS (ex.: título em maiúsculas):
    # a regra é sobre as palavras, então compara sem diferenciar maiúsculas
    corpo = ctx['pagina'].inner_text('body')
    assert texto.casefold() in corpo.casefold(), f'"{texto}" não aparece na tela'

@then('a tela mostra o aviso de simulação do próprio curso')
def mostra_aviso(ctx):
    pg = ctx['pagina']; aviso = pg.evaluate('() => __KORA_QA__.textos.avisoSimulacao')
    corpo = ' '.join(pg.inner_text('body').split()).casefold()
    assert aviso and ' '.join(aviso.split()).casefold() in corpo, 'O aviso de simulação não aparece na tela'

@then(parsers.parse('o aviso de simulação contém "{trecho}"'))
def aviso_contem(ctx, trecho):
    aviso = ctx['pagina'].evaluate('() => __KORA_QA__.textos.avisoSimulacao')
    assert trecho in aviso, f'O aviso não contém "{trecho}": {aviso}'

@then('nenhuma tela tem rolagem lateral')
def sem_lateral(ctx):
    ruins = [f"{t['tela']} ({t['lateral']} px)" for t in ctx['telas'] if t['lateral'] > 1]
    assert not ruins, f'Rolagem lateral em {ctx["tamanho"]}: {ruins}'

@then(parsers.parse('nenhum botão visível é menor que {px:d} px'))
def botoes(ctx, px):
    ruins = [f"{t['tela']}: {', '.join(sorted(set(t['pequenos']))[:4])}" for t in ctx['telas'] if t['pequenos']]
    assert not ruins, f'Botões menores que {px} px em {ctx["tamanho"]}:\n  ' + '\n  '.join(ruins[:10])

@then('o progresso continua completo')
def progresso(ctx):
    pg = ctx['pagina']
    ok = pg.evaluate("""() => { const e = __KORA_QA__.estado();
      const caps = __KORA_QA__.telas().filter(t => t.id.startsWith('capitulo:')).length;
      return (e.done || []).length >= caps - 1; }""")
    assert ok, 'O progresso não voltou depois de recarregar'

@then(parsers.parse('o jogo criou no máximo {n:d} elemento de áudio'))
def players(ctx, n):
    assert ctx['players'] <= n, f'O jogo criou {ctx["players"]} elementos de áudio para tocar as falas'

@then('a verificação de acessibilidade não acha problema grave')
def axe(ctx):
    pg = ctx['pagina']
    # mede com a tela parada: no meio de um fade os botões estão semitransparentes e o
    # contraste cai (no Pulsar a falha aparecia em 1 de 2 rodadas)
    pg.emulate_media(reduced_motion='reduce')
    pg.evaluate("""() => Promise.race([
      Promise.all(document.getAnimations().map(a => a.finished.catch(() => {}))),
      new Promise(r => setTimeout(r, 3000))])""")
    pg.wait_for_timeout(300)
    pg.add_script_tag(content=AXE)
    r = pg.evaluate("""async () => { const r = await axe.run(document, {resultTypes:['violations']});
      return r.violations.filter(v => v.impact === 'critical' || v.impact === 'serious')
        .map(v => ({regra: v.id, impacto: v.impact, ajuda: v.help, quantos: v.nodes.length,
                    exemplo: (v.nodes[0] && v.nodes[0].target.join(' ')) || ''})); }""")
    assert not r, 'Problemas graves de acessibilidade:\n  ' + '\n  '.join(
        f"{v['regra']} ({v['impacto']}, {v['quantos']}×): {v['ajuda']} — ex.: {v['exemplo'][:60]}" for v in r)

@then('cada um é igual à imagem aprovada')
def igual_aprovada(ctx):
    from PIL import Image, ImageChops
    curso = re.sub(r'[^a-z0-9]+', '-', ctx['pagina'].evaluate('() => __KORA_QA__.chave').lower())
    w, h = ctx['tamanho']; faltam, difs = [], []
    for niv, png in ctx['certificados'].items():
        # cada ambiente desenha as letras de um jeito: uma referência aprovada por ambiente
        ref = REFS / curso / AMBIENTE / f'certificado_{niv}_{w}x{h}.png'
        novo = SAIDA / 'certificados' / curso / ref.name
        novo.parent.mkdir(parents=True, exist_ok=True); novo.write_bytes(png)
        if not ref.exists():
            faltam.append(str(novo)); continue
        a, b = Image.open(ref).convert('RGB'), Image.open(io.BytesIO(png)).convert('RGB')
        if a.size != b.size:
            difs.append(f'{niv}: tamanho {b.size} ≠ aprovado {a.size}'); continue
        d = ImageChops.difference(a, b).convert('L').point(lambda v: 255 if v > 24 else 0)
        n = sum(1 for v in d.getdata() if v)
        if n > 0.001 * a.size[0] * a.size[1]:
            d.save(novo.with_name(novo.stem + '_diferenca.png'))
            difs.append(f'{niv}: {n} pixels diferentes (veja {novo.stem}_diferenca.png)')
    assert not difs, 'Certificado diferente do aprovado:\n  ' + '\n  '.join(difs)
    if faltam:
        pytest.skip('Sem imagem aprovada ainda. Geradas para aprovação: ' + ', '.join(faltam))


# ── Dicionário do time ────────────────────────────────────────────────────────
def _formas(t):
    fs = [t.get('oficial', '')] + list(t.get('mercado') or [])
    return [f for f in fs if f and len(f) >= 3]

def _acha(forma, texto):
    return re.search(r'(?<![\w-])' + re.escape(forma.lower()) + r'(?![\w-])', texto.lower())

@then('todo termo tem nome oficial e explicação simples')
def dic_oficial(ctx):
    ruins = [t.get('oficial') or str(t)[:40] for t in ctx['dic'] if not t.get('oficial') or len(t.get('explicacao', '')) < 15]
    assert ctx['dic'], 'O dicionário está vazio'
    assert not ruins, f'Termos sem nome oficial ou sem explicação: {ruins[:10]}'

@then('todo termo traz pelo menos um jeito de falar do mercado')
def dic_mercado(ctx):
    ruins = [t['oficial'] for t in ctx['dic'] if not t.get('mercado')]
    assert not ruins, f'Termos sem jeito de falar do mercado: {ruins[:10]}'

@then('nenhum nome de termo aparece nos textos antes do ponto onde ele é apresentado')
def dic_ordem(ctx):
    textos = ctx['textos']                       # [{onde, texto}] na ordem em que o aluno vê
    pos = {x['onde']: i for i, x in enumerate(textos)}
    ruins = []
    for t in ctx['dic']:
        ap = t.get('apresentadoEm')
        if ap not in pos:
            ruins.append(f"{t['oficial']}: apresentadoEm '{ap}' não existe nos textos"); continue
        for f in _formas(t):
            for i, x in enumerate(textos[:pos[ap]]):
                if _acha(f, x['texto']):
                    ruins.append(f"\"{f}\" aparece em {x['onde']}, antes de ser apresentado em {ap}"); break
    assert not ruins, 'Jargão antes da explicação:\n  ' + '\n  '.join(ruins[:15])

@then('o aluno consegue abrir o dicionário pelo jogo')
def dic_abre(ctx):
    pg = ctx['pagina']
    if 'dicionario' not in _telas(pg):
        pytest.fail('O painel não lista a tela "dicionario" (o aluno precisa abrir o Dicionário do time pelo jogo)')
    pg.evaluate("() => __KORA_QA__.progressoCompleto()")
    pg.evaluate("() => __KORA_QA__.irPara('dicionario')"); pg.wait_for_timeout(600)
    corpo = pg.inner_text('body').casefold()
    faltam = [t['oficial'] for t in ctx['dic'] if t['oficial'].casefold() not in corpo]
    assert not faltam, f'Termos que não aparecem na tela do dicionário: {faltam[:10]}'


@then('nada sai da moldura nem encosta em outra parte')
def cert_cabe(ctx):
    ruins = [f"{niv}: fora da moldura {g['fora']}" for niv, g in ctx['geometria'].items() if g['fora']]
    ruins += [f"{niv}: sobreposição {g['sobre']}" for niv, g in ctx['geometria'].items() if g['sobre']]
    assert not ruins, f'Certificado transbordando em {ctx["tamanho"]}:\n  ' + '\n  '.join(ruins)


@then('nenhuma fala toca de novo ao revelar')
def revela_sem_repetir(ctx):
    r = ctx['revela']
    assert not r['repetidas'], (f'{len(r["repetidas"])} de {r["vistos"]} botões de revelar repetiram a fala que já tinha tocado: '
                                + '; '.join(r['repetidas'][:6]))
