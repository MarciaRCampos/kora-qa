#!/usr/bin/env python3
"""Verificador do Código Baobá (Kora EduTech), adaptado do qa/checar.py do Missão Commit.

Uso:  KORA_JOGO=<caminho do index.html> python3 qa/checar.py [URL]   (padrão: o jogo de KORA_JOGO num servidor local)
Sai com código 1 se achar ERRO; AVISOs não derrubam a execução.
"""
import json, re, sys, unicodedata, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ambiente as A   # jogo (KORA_JOGO), servidor local e pasta de saída
from partes import partes, citada
from difflib import SequenceMatcher
from playwright.sync_api import sync_playwright

ERROS, AVISOS = [], []
def erro(c, m): ERROS.append(f"[{c}] {m}")
def aviso(c, m): AVISOS.append(f"[{c}] {m}")
def norm(t):
    t = unicodedata.normalize('NFKD', (t or '').lower())
    t = ''.join(c for c in t if not unicodedata.combining(c))
    return re.sub(r'[^a-z0-9 ]', ' ', re.sub(r'\s+', ' ', t)).strip()

LER = r"""() => {
  const falas = [];   // [who, texto, origem]
  const addCena = (lista, origem) => (lista||[]).forEach(f => { falas.push([f[0], f[1], origem]);
      const op=f[2]||{}; (op.escolhas||[]).forEach(e => (e.resp||[]).forEach(r => falas.push([r[0], r[1], origem+' (resposta)']))); });
  CAPS.forEach(c => c.passos.forEach((p,i) => { if (p.falas) addCena(p.falas, `cap ${c.id} passo ${i}`); }));
  addCena(ABERTURA_FALAS, 'abertura');
  Object.entries(AULA_FALA).forEach(([t,f]) => falas.push(['nina', f, 'aula '+t]));
  Object.entries(typeof BASES!=='undefined'?BASES:{}).forEach(([b,B]) => falas.push(['nina', B.fala, 'base rápida '+b]));
  Object.entries(RESUMO).forEach(([id,r]) => falas.push(['nar', 'O que você aprendeu. '+r.join(' '), 'resumo cap '+id]));
  const chaves = new Set(), semAudio = [];
  const trat0 = S.trat;
  falas.forEach(([w,t,o]) => { if (w==='voce') return;
    const gen = /\{[^{}|]*\|[^{}|]*\}/.test(t);
    (gen ? ['ele','ela'] : [trat0]).forEach(tr => { S.trat = tr; const k = chaveFala(w, t); chaves.add(k); if (!DUB.has(k)) semAudio.push(k+' · '+o+' · '+t.slice(0,50)); }); });
  S.trat = trat0;
  return {
    caps: CAPS.map(c => ({id:c.id, titulo:c.titulo, tipos:c.passos.map(p=>p.t),
       quizzes: c.passos.filter(p=>p.t==='quiz').map(p=>({titulo:p.titulo, entrevista:!!p.entrevista, perguntas:p.perguntas.map(q=>({p:q.p, ops:q.ops, r:q.r}))})),
       aulas: c.passos.filter(p=>p.t==='aula').map(p=>({titulo:p.titulo, texto:[...(p.paras||[]), ...(p.fatos||[]).flat(), p.python||'', p.portugol||'', p.real||''].join('\n')})),
       codigo: c.passos.filter(p=>p.t==='codigo').map(p=>p.lista) })),
    provas: Object.fromEntries(Object.entries(PROVAS).map(([k,v]) => [k, v.map(q=>({p:q.p, ops:q.ops, r:q.r}))])),
    resumo: Object.keys(RESUMO),
    ex: Object.fromEntries(Object.entries(EX).map(([k,v]) => [k, v.map(e=>({id:e.id, enun:e.enun, inicial:e.inicial, solucao:e.solucao, dica:e.dica}))])),
    dub: [...DUB], chaves: [...chaves], semAudio,
    aulasFala: Object.keys(AULA_FALA), aulasTitulos: CAPS.flatMap(c=>c.passos.filter(p=>p.t==='aula').map(p=>p.titulo)),
  };
}"""

# palavras de Python que precisam ser ensinadas antes de aparecer num exercício
TERMOS = ['input', 'int(', 'float(', 'str(', 'elif', 'while', 'for ', 'range', 'break', 'append', 'len(', 'sum(',
          'def ', 'return', 'try', 'except', 'split', 'strip', 'upper', 'lower', 'replace', 'items()', 'open(',
          'sorted', 'f"', '[:', '//', '%', ' in ', 'not ', ' and ', ' or ']

DICAS = r"""() => {
  const prosa = p => [...(p.paras||[]), ...(p.fatos||[]).map(f=>f.join(' — ')), p.real||''].join('\n');
  const item = (onde, e) => ({onde, id:e.id, inicial:e.inicial||'', solucao:e.solucao, dica:e.dica||'',
      roteiro: typeof roteiroTexto==='function' ? roteiroTexto(e) : [], rpartes: typeof roteiroPartes==='function' ? roteiroPartes(e).map(x=>x.k) : null});
  const caps = CAPS.map(c => ({id:c.id, parte:c.parte||(c.id<=9?1:2),   // os projetos abrem no fim da Parte 1 (cap 9)
      prosa: c.passos.filter(p=>p.t==='aula').map(prosa).join('\n'),
      itens: c.passos.filter(p=>p.t==='codigo').flatMap(p=>EX[p.lista].map(e=>item(`cap ${c.id} ${e.id}`, e)))}));
  const proj = Object.entries(PROJ).map(([k,P]) => ({k, itens: P.etapas.map(e=>item(`projeto ${k} ${e.id}`, e))}));
  const bases = Object.fromEntries(Object.entries(typeof BASES!=='undefined'?BASES:{}).map(([k,B]) => [k, {caps:B.caps||[],
      texto:[B.porque||'', ...(B.itens||[]).map(i=>i.join(' — '))].join('\n')}]));
  const usaBase = Object.fromEntries(Object.keys(PROJ).map(k=>[k, Object.entries(typeof BASES!=='undefined'?BASES:{}).filter(([b,B])=>(B.projeto||'vendas')===k).map(([b])=>b)]));
  return {caps, proj, bases, usaBase};
}"""

def checar_dicas(D):
    """Regras dica-incompleta e nao-explicado (revisão de 23/11/2026, depois do aviso de aluno no QueryZero)."""
    def confere(it, explicado):
        ps = partes(it['solucao'], it['inicial'])
        if it['rpartes'] is None: erro('roteiro', f"{it['onde']}: o jogo não mostra o roteiro da resposta junto com a dica")
        elif ps != it['rpartes']:
            erro('roteiro', f"{it['onde']}: o roteiro do jogo {it['rpartes']} não bate com as partes da resposta {ps}")
        texto = it['dica'] + '\n' + '\n'.join(it['roteiro'])
        falta = [x for x in ps if not citada(x, texto)]
        if falta: erro('dica-incompleta', f"{it['onde']}: a dica, com o roteiro, não cita {falta}")
        so_dica = [x for x in ps if not citada(x, it['dica'])]
        if so_dica: aviso('dica-sem-roteiro', f"{it['onde']}: só o roteiro cita {so_dica} (a dica sozinha não)")
        nao = [x for x in ps if not x.startswith('fn:') and not citada(x, explicado)]
        if nao: erro('nao-explicado', f"{it['onde']}: a resposta usa {nao}, que nenhuma aula explica em texto até aqui")
    acum = ''; parte1 = ''
    for c in D['caps']:
        acum += '\n' + c['prosa']
        if c['parte'] == 1: parte1 = acum
        for it in c['itens']: confere(it, acum)
    for P in D['proj']:
        extra = '\n'.join(D['bases'][b]['texto'] for b in D['usaBase'].get(P['k'], []) if b in D['bases'])
        for it in P['itens']: confere(it, parte1 + '\n' + extra)

GUIAS = r"""async () => {
  const out=[];
  PY.iniciar(); for(let i=0;i<600&&PY.estado!=='pronto';i++){ if(PY.estado==='falhou') return {erro:'python não carregou'}; await new Promise(r=>setTimeout(r,250)); }
  for(const C of CAPS){ C.passos.forEach((p,pi)=>{ if(p.t==='guia') out.push({cap:C.id, pi, p}); }); }
  const res=[];
  for(const {cap,pi,p} of out){ let code=null, nv=null; const qs=[];
    for(const [qi,q] of p.quadros.entries()){ if(q.code!=null) code=q.code; if('mundo' in q) nv=q.mundo;
      const r={qi, p:q.p, t:q.t, infinito:false, parou:false, term:!!q.term, temRet:!!RET[q.p], linhas:code?code.split('\n').length:0, hl:q.hl||[], de:q.de||1, prever:!!q.prever, saida:q.saida, bit:!!q.bit, ok:q.ok, code};
      if(q.saida!=null){ const x=await PY.rodar(code, q.entrada?[{d:'aula',entradas:q.entrada}]:[], 'rodar'); r.real=(x.saida||'').replace(/\n$/,'')+(x.erro?((x.saida?'\n':'')+txtErro(x.erro)):''); }
      if(q.bit){ const sim=guiaSimula(nv, code||''); r.bitok=!!sim.res.ok; r.motivo=sim.res.motivo||''; }
      if(q.infinito){ const x=await PY.rodar(code, [], 'rodar'); r.infinito=true; r.parou=!x.timeout;
        for(let i=0;i<600&&PY.estado!=='pronto';i++) await new Promise(r=>setTimeout(r,250)); }   // o jogo reinicia o Python depois de interromper
      qs.push(r); }
    res.push({cap, pi, titulo:p.titulo, qs});
  }
  return {res, sem: CAPS.filter(c=>![0,9].includes(c.id) && !c.passos.some(p=>p.t==='guia')).map(c=>c.id)};
}"""

def checar_guias(G):
    """Aulas guiadas (26/11/2026): código executado de verdade, destaques, retratos, pausas e tamanho das falas."""
    if 'erro' in G: erro('guia', G['erro']); return
    for g in G['res']:
        onde = f"cap {g['cap']} aula guiada"
        if g['pi'] != 1: erro('guia', f"{onde}: devia ser o passo logo depois da cena de abertura (está no passo {g['pi']})")
        if len(g['qs']) < 5: erro('guia', f"{onde}: só {len(g['qs'])} quadros")
        if not any(q['prever'] for q in g['qs']): erro('guia', f"{onde}: falta a pausa 'Antes de rodar, pense'")
        if not any(q['saida'] is not None or q['bit'] for q in g['qs']): erro('guia', f"{onde}: nenhum quadro mostra resultado real")
        for q in g['qs']:
            w = f"{onde}, quadro {q['qi']+1}"
            if not q['temRet']: erro('guia', f"{w}: personagem '{q['p']}' sem retrato")
            for h in q['hl']:
                if not (q.get('de',1) <= h <= q['linhas']): erro('guia', f"{w}: destaque na linha {h}, mas o painel tem {q['linhas']} linhas")
            if q['prever'] and q['saida'] is None and not q['bit']: erro('guia', f"{w}: pausa para pensar sem resultado para revelar")
            if q.get('term') and not q.get('infinito'): erro('guia', f"{w}: terminal escrito à mão, sem execução de verdade")
            if q.get('infinito') and q.get('parou'): erro('guia', f"{w}: a aula diz que é loop infinito, mas o código terminou sozinho")
            if q['saida'] is not None and q.get('real') != q['saida']:
                erro('guia', f"{w}: a saída mostrada não é a real.\n      mostrada: {q['saida']!r}\n      real:     {q.get('real')!r}")
            if q['bit'] and q['ok'] is not None and q['bitok'] != q['ok']:
                erro('guia', f"{w}: o Bit {'conclui' if q['bitok'] else 'falha'} no simulador ({q['motivo']}), mas a aula diz o contrário")
            if len(q['t']) > 300: aviso('guia-fala-longa', f"{w}: fala com {len(q['t'])} caracteres (máximo sugerido: 300)")
    if G['sem']: aviso('guia-falta', f"capítulos ainda sem aula guiada: {G['sem']}")

def hashFala(t):
    x = 5381
    for ch in t: x = ((x * 33) & 0xffffffff) ^ ord(ch)
    return format(x, '08x')[:6]

def extras_do_html(html):
    """Falas montadas direto no código: contos dos búzios e chamadas falarFala('quem','texto',...)."""
    ks = set()
    for who, t in re.findall(r"falarFala\('(\w+)','((?:[^'\\]|\\.)*)','", html): ks.add(who + '_' + hashFala(t))
    i = html.find("const conto=parte===1?'")
    if i > 0:
        for t in re.findall(r"'((?:[^'\\]|\\.)*)'", html[i:i+8000])[:2]:
            ks.add('ayo_' + hashFala(t.replace('\\n', '\n').replace("\\'", "'")))
    return ks

def checar(d, audios_arquivo):
    caps = d['caps']
    # 1. respostas válidas e prova repetindo quiz do mesmo capítulo
    todas = []
    for c in caps:
        prova = d['provas'].get(str(c['id']), [])
        for q in prova:
            todas.append((c['id'], 'prova', q['p'], q['ops'][q['r']] if isinstance(q['r'], int) and q['r'] < len(q['ops']) else None, q))
        for z in c['quizzes']:
            for q in z['perguntas']:
                todas.append((c['id'], 'quiz', q['p'], q['ops'][q['r']] if isinstance(q['r'], int) and q['r'] < len(q['ops']) else None, q))
    for cid, orig, p, certa, q in todas:
        if certa is None: erro('resposta', f"cap {cid}: {orig} sem resposta certa válida — {p[:60]}")
        if len(q['ops']) < 2: erro('resposta', f"cap {cid}: {orig} com menos de 2 opções — {p[:60]}")
        if len(set(o.strip().lower() for o in q['ops'])) != len(q['ops']): erro('resposta', f"cap {cid}: {orig} com opções repetidas — {p[:60]}")
    for i in range(len(todas)):
        for j in range(i+1, len(todas)):
            a, b = todas[i], todas[j]
            sim = SequenceMatcher(None, norm(a[2]), norm(b[2])).ratio()
            if a[0] == b[0] and a[1] != b[1] and (sim > 0.7 or (a[3] and b[3] and norm(a[3]) == norm(b[3]) and len(norm(a[3])) > 12)):
                erro('repetida', f"cap {a[0]}: prova e quiz fazem a mesma pergunta (semelhança {sim:.2f}) — {a[2][:60]}")
            elif a[0] != b[0] and sim > 0.85:
                aviso('repetida', f"caps {a[0]} e {b[0]}: pergunta quase igual — {a[2][:60]}")
    # 2. estrutura
    for c in caps:
        if c['id'] == 0: continue
        fim_de_parte = 'final' in c['tipos']
        if str(c['id']) not in d['provas'] and not fim_de_parte: erro('estrutura', f"cap {c['id']} ({c['titulo']}): sem prova rápida")
        if str(c['id']) not in d['resumo'] and not fim_de_parte: erro('estrutura', f"cap {c['id']} ({c['titulo']}): sem resumo")
        if 'aula' not in c['tipos'] and not fim_de_parte: erro('estrutura', f"cap {c['id']}: sem aula")
    # 3. entrevista simulada
    for c in caps:
        if 'entrevista' in norm(c['titulo']) and 'simulada' not in norm(c['titulo']):
            erro('entrevista', f"cap {c['id']}: título '{c['titulo']}' sem 'simulada'")
        for z in c['quizzes']:
            if z['entrevista'] and 'simulada' not in norm(z['titulo']):
                erro('entrevista', f"cap {c['id']}: quiz de entrevista '{z['titulo']}' sem 'simulada'")
    # 4. áudio
    dub, chaves = set(d['dub']), set(d['chaves']) | d.get('extras', set())
    fixos = lambda k: k.startswith('ayo_') or (k.startswith('nar_') and False)
    orfas = sorted(k for k in dub - chaves)
    # contos e resumos são montados em código: só avisar
    if orfas: aviso('audio', f"{len(orfas)} gravações não batem com nenhuma fala de cena/aula/abertura (contos e resumos são montados no código; conferir): {orfas[:12]}")
    for k in d['semAudio']: aviso('audio-falta', k)
    falta_arq = sorted(k for k in dub if k not in audios_arquivo)
    if falta_arq: erro('audio', f"{len(falta_arq)} chaves na lista DUB sem arquivo em audio/: {falta_arq[:8]}")
    sobra = sorted(k for k in audios_arquivo if k not in dub)
    if sobra: aviso('audio', f"{len(sobra)} arquivos em audio/ fora da lista DUB: {sobra[:8]}")
    falta_aula = set(d['aulasTitulos']) - set(d['aulasFala'])
    if falta_aula: erro('aula-voz', f"aulas sem roteiro de narração: {sorted(falta_aula)}")
    # 5. termo de Python usado em exercício antes de aparecer numa aula ou exercício anterior
    vistos = set()
    for c in caps:
        for a in c['aulas']:
            for t in TERMOS:
                if t in a['texto']: vistos.add(t)
        for lista in c['codigo']:
            for e in d['ex'].get(lista, []):
                ensinado_aqui = (e['enun'] or '') + (e['dica'] or '') + (e['inicial'] or '')
                for t in TERMOS:
                    if t in (e['solucao'] or '') and t not in vistos and t not in ensinado_aqui:
                        aviso('nao-ensinado', f"cap {c['id']} {e['id']}: a solução usa '{t.strip()}' antes de ser ensinado (nem o enunciado nem a dica citam)")
                for t in TERMOS:
                    if t in ensinado_aqui or t in (e['solucao'] or ''): vistos.add(t)

def estaticos(html):
    """Erros que já escaparam uma vez e não podem voltar (revisão de 20/11/2026)."""
    import re as _re
    # regras de 21/11/2026: tela cheia desde a abertura e aviso de certificado ao site
    if "btTela('abtela0')" not in html or "btTela('abtela')" not in html: erro('abertura', 'abertura sem botão de tela cheia (portão e controles)')
    if "tipo:'certificado'" not in html or html.count('avisarCert(dc)') < 2: erro('certificado', 'o certificado não avisa o site (tipo certificado) na tela do certificado e no final')
    if 'verificacaoUrl' not in html: erro('certificado', 'o endereço de verificação não lê window.__MESTRES_GRIOTS__.verificacaoUrl')
    # o jogo mora no site da Kora: nenhum link para o GitHub Pages
    if 'github.io' in html: erro('links', 'link para github.io no jogo (a hospedagem é no site da Kora)')
    # certificado: dentro do site, o html2canvas não funciona (claude/certificado-template.md, "Exportação dentro do site")
    if 'html2canvas' in html and 'renderizarCertificado' not in html: erro('certificado', 'exporta o certificado só com html2canvas: no site sai em branco')
    # copiar texto: no iframe do site a API nova é bloqueada; tudo passa por copiarTexto (com execCommand de reserva)
    diretos = len(_re.findall(r'navigator\.clipboard\.writeText\(', html))
    if diretos > 1 or 'execCommand(\'copy\')' not in html: erro('copiar', f'cópia sem reserva execCommand ({diretos} chamadas diretas à área de transferência)')
    # telas por cima de tudo (ex.: apagão) precisam ter id e ser removidas ao voltar ao mapa
    for m in _re.finditer(r"createElement\('div'\); (\w+)\.className='tela-cheia'", html):
        trecho = html[max(0, m.start() - 200):m.start() + 300]
        if '.id=' not in trecho: erro('telas', 'tela cheia criada sem id: ela fica presa na tela ao voltar (ex.: apagão)')
    # avisos (toast) não podem tapar botões
    if _re.search(r'\.toast\{[^}]*\}', html) and 'pointer-events:none' not in _re.search(r'\.toast\{[^}]*\}', html).group(0): erro('toast', 'o aviso (toast) tapa os botões: falta pointer-events:none')

def main():
    url = sys.argv[1] if len(sys.argv) > 1 else A.URL
    pasta = str(A.AUDIO)
    arqs = {f[:-4] for f in os.listdir(pasta) if f.endswith('.mp3')}
    with sync_playwright() as pw:
        b = pw.chromium.launch(); pg = b.new_page(); console = []
        pg.on('console', lambda m: console.append(m.text) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: console.append('pageerror: ' + str(e)))
        pg.goto(url); pg.wait_for_timeout(1000)
        d = pg.evaluate(LER); D = pg.evaluate(DICAS); G = pg.evaluate(GUIAS); b.close()
    for c in console: erro('console', c[:120])
    d['extras'] = extras_do_html(A.html())
    checar(d, arqs)
    checar_dicas(D)
    checar_guias(G)
    estaticos(A.html())
    print(f"{len(d['caps'])-1} capítulos · {sum(len(v) for v in d['ex'].values())} exercícios · {len(d['dub'])} gravações")
    for e in ERROS: print('❌', e)
    for a in AVISOS: print('⚠️ ', a)
    print(f"\n{len(ERROS)} erro(s), {len(AVISOS)} aviso(s)")
    sys.exit(1 if ERROS else 0)

main()
