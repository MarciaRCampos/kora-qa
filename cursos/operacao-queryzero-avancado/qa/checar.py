#!/usr/bin/env python3
"""Verificador do curso-jogo Operação QueryZero (Kora EduTech).

Adaptado do qa/checar.py do Missão Commit. Abre o HTML num navegador, lê a
estrutura do curso (fases, teoria, didática, cenas, vozes, projetos) e procura
os erros que escapam numa leitura humana. Uso:

    python3 qa/checar.py dist/operacao-queryzero.html
    python3 qa/checar.py dist/operacao-queryzero-avancado.html

Sai com código 1 se achar ERRO; AVISOs não derrubam a execução.
"""
import asyncio, json, re, sys, unicodedata
from difflib import SequenceMatcher
from playwright.async_api import async_playwright

ERROS, AVISOS = [], []
def erro(c, m): ERROS.append(f"[{c}] {m}")
def aviso(c, m): AVISOS.append(f"[{c}] {m}")

def norm(t):
    t = unicodedata.normalize('NFKD', (t or '').lower())
    t = ''.join(c for c in t if not unicodedata.combining(c))
    return re.sub(r'[^a-z0-9 ]', ' ', re.sub(r'\s+', ' ', t)).strip()

def normsql(q):
    q = re.sub(r'--[^\n]*', ' ', q or '')
    return re.sub(r'\s+', ' ', q).strip().rstrip(';').lower()

# Palavras-chave de SQL que precisam ter sido ensinadas antes de aparecer num gabarito.
KEYWORDS = [
    'SELECT', 'FROM', 'WHERE', 'ORDER BY', 'DESC', 'LIMIT', 'OFFSET', 'LIKE', 'IN', 'NOT IN', 'BETWEEN',
    'DISTINCT', 'IS NULL', 'IS NOT NULL', 'COALESCE', 'AS', 'COUNT', 'SUM', 'AVG', 'MIN', 'MAX', 'ROUND',
    'GROUP BY', 'HAVING', 'CASE', 'UPPER', 'LOWER', 'TRIM', 'SUBSTR', 'LENGTH', 'INSTR', 'REPLACE',
    'STRFTIME', 'JULIANDAY', 'DATE', 'INNER JOIN', 'LEFT JOIN', 'RIGHT JOIN', 'FULL OUTER JOIN', 'CROSS JOIN',
    'JOIN', 'UNION ALL', 'UNION', 'INTERSECT', 'EXCEPT', 'EXISTS', 'NOT EXISTS', 'WITH', 'RECURSIVE',
    'ROW_NUMBER', 'RANK', 'DENSE_RANK', 'NTILE', 'PARTITION BY', 'OVER', 'LAG', 'LEAD', 'ROWS BETWEEN',
    'CREATE TABLE', 'INSERT', 'UPDATE', 'DELETE', 'BEGIN', 'COMMIT', 'ROLLBACK', 'PRIMARY KEY', 'REFERENCES',
    'CAST', 'NULLIF', 'IFNULL', 'ABS', 'FIRST_VALUE', 'LAST_VALUE', 'PRINTF', 'GROUP_CONCAT', '||',
]

# Marcas reais que não podem aparecer em dados, enunciados ou falas (regra de originalidade).
MARCAS = ['adobe', 'microsoft', 'dell', 'aws', 'amazon', 'slack', 'google', 'apple', 'uber', 'netflix',
          'oracle', 'salesforce', 'zoom', 'spotify', 'ifood', 'nubank', 'itau', 'bradesco', 'petrobras',
          'magalu', 'mercado livre', 'facebook', 'whatsapp', 'twitter', 'datadog', 'prometheus', 'ibm',
          'sap ', 'shopify', 'paypal', 'stripe', 'visa ', 'mastercard', 'samsung', 'intel ', 'nvidia', 'cisco',
          'lenovo', 'hp ', 'jira', 'trello', 'notion', 'zendesk', 'office 365', 'windows', 'iphone', 'android',
          'fortinet', 'palo alto', 'kaspersky', 'zscaler', 'infoblox', 'redis', 'banco do brasil', 'caixa economica', 'santander', 'airbnb', 'tesla', 'linkedin', 'tiktok', 'youtube']

def has_kw(text, kw):
    if kw == '||': return '||' in text
    return re.search(r'(?<![A-Za-z_])' + re.escape(kw).replace(r'\ ', r'\s+') + r'(?![A-Za-z_])', text) is not None

LER = r"""() => {
  const out = { edicao: EDICAO.id, levels: [], extras: {}, scenes: [], voices: Object.keys(window.VOICE_DATA||{}),
                projetos: [], tela: document.body.innerText, base: (EDICAO.baseRapida && typeof BaseRapida !== 'undefined') ? BaseRapida.TOPICS : null };
  for (const l of LEVELS) {
    out.levels.push({ id: l.id, tier: l.tier, title: l.title, mod: l.certModule, briefing: l.briefing,
      objective: l.objective, hint: l.hint, theory: l.theory, seed: l.seedData, ddl: l.schemaDDL,
      expected: l.expectedQuery || l.expectedDml || '', check: l.checkQuery || null, dml: !!l.checkQuery,
      roteiro: (typeof Roteiro !== 'undefined') ? Roteiro.montar(l.expectedQuery || l.expectedDml) : null });
  }
  for (const [k, v] of Object.entries(THEORY_EXTRAS)) out.extras[k] = v;
  for (const s of STORY.scenes) {
    s.shots.forEach((sh, i) => sh.lines.forEach((ln, j) => out.scenes.push({ scene: s.id, key: ln.voice || `${s.id}_${i}_${j}`, who: ln.who, text: ln.text })));
  }
  const P = (EDICAO.id === 'gratis' && typeof MINI_PROJECTS !== 'undefined') ? MINI_PROJECTS : PROJECTS;
  for (const p of P) out.projetos.push({ id: p.id, nome: p.name || p.title, tasks: p.tasks.map(t => ({ titulo: t.title, q: t.expectedQuery, ddl: t.schemaDDL || p.schemaDDL, seed: t.seedData || p.seedData, unlock: t.unlockAfter || null, brief: t.brief || t.description || '', why: p.why || '' })) });
  return out;
}"""

RODAR = r"""(lv) => {
  const r = { id: lv.id };
  try {
    const L = LEVELS.find(x => x.id === lv.id);
    window.engine.loadLevel(L);
    const gab = L.expectedQuery || L.expectedDml;
    const ok = window.validator.evaluate(gab, L);
    r.passa = !!ok.passed; r.msg = ok.passed ? '' : (ok.message || '').slice(0, 160);
    r.linhas = ok.userResult ? ok.userResult.values.length : null;
    window.engine.loadLevel(L);
    const tab = (L.schemaDDL.match(/CREATE TABLE\s+(\w+)/i) || [])[1];
    const errada = window.validator.evaluate(`SELECT * FROM ${tab};`, L);
    r.erradaPassa = !!errada.passed && !L.expectedDml;
    window.engine.loadLevel(L);
    const vazia = window.validator.evaluate(`SELECT 1 WHERE 0;`, L);
    r.vaziaPassa = !!vazia.passed;
    // aluno que não escreve o desempate extra (", algo_id ASC" no fim do ORDER BY)
    const semDesempate = (L.expectedQuery || '').replace(/,\s*[\w.]+_id\s+ASC(\s*(LIMIT\s+\d+)?\s*;?\s*)$/i, '$1');
    if (L.expectedQuery && semDesempate !== L.expectedQuery) {
      window.engine.loadLevel(L);
      r.semDesempate = !!window.validator.evaluate(semDesempate, L).passed;
    }
  } catch (e) { r.passa = false; r.msg = 'exceção: ' + e.message; }
  return r;
}"""

RODAR_PROJ = r"""(p) => {
  const res = [];
  const P = (EDICAO.id === 'gratis' && typeof MINI_PROJECTS !== 'undefined') ? MINI_PROJECTS : PROJECTS;
  const proj = P.find(x => x.id === p);
  proj.tasks.forEach((t, i) => {
    try {
      const fake = { id: 'proj', schemaDDL: t.schemaDDL || proj.schemaDDL, seedData: t.seedData || proj.seedData, expectedQuery: t.expectedQuery, checkQuery: t.checkQuery };
      window.engine.loadLevel(fake);
      const ok = window.validator.evaluate(t.expectedQuery, fake);
      res.push({ i, passa: !!ok.passed, linhas: ok.userResult ? ok.userResult.values.length : null, msg: ok.passed ? '' : (ok.message||'').slice(0,140) });
    } catch (e) { res.push({ i, passa: false, msg: 'exceção: ' + e.message }); }
  });
  return res;
}"""

def checar(d, runs, projruns):
    L = d['levels']; n = len(L); ed = d['edicao']
    # ---------- 1. gabaritos ----------
    for lv, r in zip(L, runs):
        tag = f"fase {L.index(lv)+1} (id {lv['id']})"
        if not r.get('passa'):
            erro('gabarito', f"{tag}: o gabarito não passa na própria correção — {r.get('msg')}")
        if r.get('erradaPassa'):
            erro('gabarito', f"{tag}: SELECT * da tabela principal é aceito como resposta")
        if r.get('vaziaPassa'):
            erro('gabarito', f"{tag}: resposta vazia é aceita (o gabarito volta vazio?)")
        m_des = re.search(r',\s*(?:\w+\.)?(\w+_id)\s+ASC\s*(?:LIMIT\s+\d+)?\s*;?\s*$', lv['expected'] or '', re.I)
        col_des = m_des.group(1) if m_des else ''
        ordem_txt = (lv['objective'] or '')[(lv['objective'] or '').lower().find('orden'):] if 'orden' in (lv['objective'] or '').lower() else ''
        if r.get('semDesempate') is False and not re.search(r'empate|desempate', lv['objective'] or '', re.I) and not (col_des and col_des in ordem_txt):
            erro('gabarito', f"{tag}: a resposta sem o desempate por id é recusada, mas o enunciado não pede desempate")
        if r.get('linhas') == 0 and not lv['dml']:
            aviso('gabarito', f"{tag}: o gabarito volta 0 linhas")
    for p, rs in zip(d['projetos'], projruns):
        for r in rs:
            if not r['passa']:
                erro('projeto', f"projeto {p['id']} entrega {r['i']+1}: gabarito não passa — {r['msg']}")
            elif r['linhas'] == 0:
                aviso('projeto', f"projeto {p['id']} entrega {r['i']+1}: gabarito volta 0 linhas")

    # ---------- 2. capítulos de 5 fases: prova rápida e didática ----------
    if n % 5:
        erro('estrutura', f"{n} fases não fecham capítulos de 5 (a prova rápida usa a 5ª fase do capítulo)")
    for c in range(n // 5):
        caps = L[c*5:c*5+5]
        prova = caps[-1]
        for o in caps[:-1]:
            if normsql(o['expected']) == normsql(prova['expected']):
                erro('repetida', f"capítulo {c+1}: a prova rápida (fase {c*5+5}) tem o mesmo gabarito da fase {L.index(o)+1}")
            sim = SequenceMatcher(None, norm(o['objective']), norm(prova['objective'])).ratio()
            if sim > 0.85:
                erro('repetida', f"capítulo {c+1}: a prova rápida repete o enunciado da fase {L.index(o)+1} (semelhança {sim:.2f})")
        tiers = {x['tier'] for x in caps}
        if len(tiers) > 1:
            erro('estrutura', f"capítulo {c+1} mistura trilhas {tiers}")
    for i in range(n):
        for j in range(i+1, n):
            if normsql(L[i]['expected']) == normsql(L[j]['expected']):
                erro('repetida', f"fases {i+1} e {j+1} têm o mesmo gabarito")
            elif SequenceMatcher(None, norm(L[i]['objective']), norm(L[j]['objective'])).ratio() > 0.9:
                aviso('repetida', f"fases {i+1} e {j+1}: enunciados quase iguais")

    vistosTitulos = set()
    for i, lv in enumerate(L):
        th = lv['theory'] or {}
        for campo in ('title', 'explanation', 'syntax', 'example'):
            if not th.get(campo):
                erro('didatica', f"fase {i+1}: teoria sem '{campo}'")
        x = d['extras'].get(th.get('title'))
        if not x:
            erro('didatica', f"fase {i+1}: conceito '{th.get('title')}' sem analogia/erro comum/resumo (THEORY_EXTRAS)")
        else:
            for campo in ('analogy', 'commonError', 'summary'):
                if not x.get(campo):
                    erro('didatica', f"fase {i+1}: '{th.get('title')}' sem '{campo}'")
        if not lv.get('hint'):
            aviso('didatica', f"fase {i+1}: sem dica")
        vistosTitulos.add(th.get('title'))

    # ---------- 3b. palavra-chave do gabarito explicada em texto (não só na sintaxe) ----------
    # Lição do feedback de 23/11: o FROM aparecia na sintaxe e nos gabaritos, mas nenhuma
    # explicação dizia o que ele faz. Toda palavra-chave usada num gabarito precisa ser
    # explicada em texto corrido (explicação, extra, analogia, erro comum ou Base rápida) até aquela fase.
    explicado = set()
    for t in d.get('base') or []:
        txt = ' '.join(str(t.get(k) or '') for k in ('title', 'def', 'error'))
        for kw in KEYWORDS:
            if has_kw(txt, kw): explicado.add(kw)
    for i, lv in enumerate(L):
        th = lv['theory'] or {}
        x = d['extras'].get(th.get('title')) or {}
        prosa = ' '.join(str(th.get(k) or '') for k in ('title', 'explanation')) + ' ' + ' '.join(str(x.get(k) or '') for k in ('extra', 'analogy', 'commonError'))
        for kw in KEYWORDS:
            if has_kw(prosa, kw): explicado.add(kw)
        for kw in KEYWORDS:
            if kw in ('JOIN', 'IN', '||') or kw in explicado: continue
            if kw == 'AS' and 'AS' not in explicado and has_kw(prosa, 'apelido'): continue
            if has_kw(lv['expected'], kw):
                erro('nao-explicado', f"fase {i+1}: o gabarito usa '{kw}', mas nenhuma explicação em texto diz o que ele faz (só aparece na sintaxe ou no exemplo)")
                explicado.add(kw)

    # ---------- 3c. dica completa (feedback de aluno, 23/11/2026: a dica não falava do FROM) ----------
    # Toda dica, junto com o roteiro da resposta, cita todas as partes do gabarito e a tabela do FROM.
    for i, lv in enumerate(L):
        rot = lv.get('roteiro')
        if rot is None:
            erro('dica-sem-roteiro', 'o roteiro da resposta (js/roteiro.js) não está no arquivo'); break
        dica = (lv['hint'] or '') + ' ' + rot
        q = re.sub(r"'(?:[^']|'')*'", "''", re.sub(r'--[^\n]*', ' ', lv['expected']))
        for kw in KEYWORDS:
            if kw in ('IN',): continue
            if has_kw(q, kw) and not has_kw(dica, kw):
                erro('dica-incompleta', f"fase {i+1}: o gabarito usa '{kw}', mas a dica não fala dele")
        m = re.search(r'\bFROM\s+([A-Za-z_]\w*)', q, re.I)
        if m and m.group(1).lower() != 'select' and m.group(1).lower() not in dica.lower():
            erro('dica-incompleta', f"fase {i+1}: a dica não diz de qual tabela vêm os dados ({m.group(1)})")
        if re.search(r'undefined|null\b', rot):
            erro('dica-incompleta', f"fase {i+1}: roteiro com texto quebrado: {rot[:80]}")

    # ---------- 3. palavra-chave usada antes de ensinada ----------
    ensinado = set()
    # Na edição Avançado, a Base rápida ensina o SQL básico antes das fases e dos projetos.
    for t in d.get('base') or []:
        txt = ' '.join(str(t.get(k) or '') for k in ('title', 'def', 'example', 'error'))
        for kw in KEYWORDS:
            if has_kw(txt, kw): ensinado.add(kw)
    for i, lv in enumerate(L):
        th = lv['theory'] or {}
        x = d['extras'].get(th.get('title')) or {}
        teoria = ' '.join(str(th.get(k) or '') for k in ('title', 'explanation', 'syntax')) + ' ' + str(x.get('extra') or '')
        proprio = ' '.join(str(lv.get(k) or '') for k in ('objective', 'hint'))
        for kw in KEYWORDS:
            if has_kw(teoria, kw): ensinado.add(kw)
        ex = re.sub(r'--[^\n]*', ' ', str(th.get('example') or ''))
        for kw in KEYWORDS:
            if kw in ('JOIN', 'IN') or kw in ensinado: continue
            if has_kw(ex, kw):
                erro('nao-ensinado', f"fase {i+1}: o exemplo da teoria usa '{kw}', que ainda não foi explicado")
        for kw in KEYWORDS:
            if has_kw(ex, kw): ensinado.add(kw)
        for kw in KEYWORDS:
            if kw in ('JOIN',) and any(has_kw(lv['expected'], k) for k in ('INNER JOIN', 'LEFT JOIN', 'RIGHT JOIN', 'FULL OUTER JOIN', 'CROSS JOIN')):
                continue
            if kw == 'IN' and has_kw(lv['expected'], 'NOT IN') and 'NOT IN' in ensinado:
                continue
            if has_kw(lv['expected'], kw) and kw not in ensinado:
                if has_kw(proprio, kw):
                    aviso('nao-ensinado', f"fase {i+1}: '{kw}' só aparece no enunciado/dica desta fase, não na teoria")
                else:
                    erro('nao-ensinado', f"fase {i+1}: o gabarito usa '{kw}' sem ter sido ensinado antes")
    for p in d['projetos']:
        for k, t in enumerate(p['tasks']):
            for kw in KEYWORDS:
                if has_kw(t['q'] or '', kw) and kw not in ensinado and kw != 'JOIN':
                    erro('nao-ensinado', f"projeto {p['id']} entrega {k+1}: usa '{kw}', que o curso não ensina")

    # ---------- 4. vozes ----------
    ks = [s['key'] for s in d['scenes']]
    voz = set(d['voices'])
    for k in set(ks):
        if ks.count(k) > 1:
            erro('audio', f"chave de voz duplicada: {k}")
    sem = [s for s in d['scenes'] if s['key'] not in voz]
    if voz and sem:
        aviso('audio', f"{len(sem)} falas sem gravação nesta edição: {[s['key'] for s in sem][:8]}")
    orfas = sorted(voz - set(ks))
    if orfas:
        erro('audio', f"{len(orfas)} gravações embutidas sem fala correspondente: {orfas[:8]}")

    # ---------- 5. números e títulos ----------
    for i, lv in enumerate(L):
        m = re.match(r'N[íi]vel (\d+)', lv['title'] or '')
        if not m or int(m.group(1)) != i + 1:
            erro('numero', f"fase {i+1}: título '{lv['title'][:40]}' não traz o número certo")
    tela = d['tela']
    for m in re.finditer(r'(\d+)\s+fases', tela):
        v = int(m.group(1))
        if v not in (n, 5) and not (ed == 'avancado' and v in (80, 115)):
            aviso('numero', f"a tela diz '{v} fases' e esta edição tem {n}")
    for i, lv in enumerate(L):
        for campo in ('briefing', 'objective', 'hint'):
            t = str(lv.get(campo) or '')
            for m in re.finditer(r'fase (\d+)', t, re.I):
                if int(m.group(1)) > n and ed == 'gratis':
                    erro('numero', f"fase {i+1}: texto cita a fase {m.group(1)}, que não existe nesta edição")

    # ---------- 6. marcas reais ----------
    def marcas(texto, onde):
        t = ' ' + norm(texto) + ' '
        for mk in MARCAS:
            if ' ' + mk.strip() + ' ' in t:
                erro('marca', f"{onde}: cita a marca real '{mk.strip()}'")
    for i, lv in enumerate(L):
        marcas(' '.join(str(lv.get(k) or '') for k in ('briefing', 'objective', 'hint', 'seed', 'expected')) + ' ' +
               ' '.join(str((lv['theory'] or {}).get(k) or '') for k in ('explanation', 'example')), f"fase {i+1}")
    for p in d['projetos']:
        for k, t in enumerate(p['tasks']):
            marcas(' '.join(str(t.get(x) or '') for x in ('seed', 'brief', 'q', 'titulo')), f"projeto {p['id']} entrega {k+1}")
    for s in d['scenes']:
        marcas(s['text'], f"cena {s['scene']}")

async def main():
    import os; url = 'file://' + os.path.abspath(sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith('--') else (os.environ.get('KORA_JOGO') or 'dist/operacao-queryzero.html'))
    async with async_playwright() as pw:
        b = await pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
        pg = await (await b.new_context()).new_page()
        console = []
        pg.on('console', lambda m: console.append(m.text) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: console.append('pageerror: ' + str(e)))
        await pg.goto(url)
        await pg.wait_for_function("window.engine && window.engine.SQL && window.validator", timeout=30000)
        await pg.wait_for_timeout(1500)
        d = await pg.evaluate(LER)
        runs = [await pg.evaluate(RODAR, lv) for lv in d['levels']]
        projruns = [await pg.evaluate(RODAR_PROJ, p['id']) for p in d['projetos']]
        # aula guiada (26/11/2026): roda todos os quadros no banco da fase e confere a saída
        guia = await pg.evaluate("() => (typeof Guia === 'undefined') ? null : { problemas: Guia.verificar(), aulas: Object.keys(GUIAS).map(Number).filter(id => LEVELS.some(l => l.id === id)).length }")
        await b.close()
    if guia is None: erro('aula-guiada', 'o motor da aula guiada (js/guia.js) não está no arquivo')
    else:
        for pr in guia['problemas']: erro('aula-guiada', pr)
    for c in console: erro('console', c[:140])
    checar(d, runs, projruns)
    print(f"Edição {d['edicao']}: {len(d['levels'])} fases · {len(d['projetos'])} projeto(s) · {len(d['scenes'])} falas · {len(d['voices'])} vozes · {guia['aulas'] if guia else 0} aula(s) guiada(s)")
    for e in ERROS: print('❌', e)
    for a in AVISOS: print('⚠️ ', a)
    print(f"\n{len(ERROS)} erro(s), {len(AVISOS)} aviso(s)")
    if '--json' in sys.argv:
        json.dump({'erros': ERROS, 'avisos': AVISOS}, open(__import__('os').path.join(__import__('os').environ.get('KORA_SAIDA') or __import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), 'saida'), 'checar.json'), 'w'), ensure_ascii=False, indent=1)
    sys.exit(1 if ERROS else 0)

asyncio.run(main())
