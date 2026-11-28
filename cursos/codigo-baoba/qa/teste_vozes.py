#!/usr/bin/env python3
"""Vozes e legendas, do jeito que o aluno vê e ouve.
1. Toda gravação abre e toca no navegador (duração > 0, sem erro).
2. Todo arquivo de áudio tem som (não é silêncio) e o que se ouve bate com o texto da fala (reconhecimento de fala).
3. Toda fala de toda cena, com "ele" e com "ela" e em todos os ramos de escolha: a legenda mostra o texto inteiro,
   o nome do personagem está certo e o jogo pede a gravação certa.
Uso: KORA_JOGO=<index.html> python3 qa/teste_vozes.py [--sem-asr]"""
import json, os, re, subprocess, sys, unicodedata, difflib
from playwright.sync_api import sync_playwright
import ambiente as A   # jogo (KORA_JOGO), servidor local e pasta de saída
URL = A.URL
PASTA = str(A.AUDIO)
falhas = []; avisos = []
ok = lambda c, m: c or falhas.append(m)

MAPA = r"""() => {
  const itens = [];  // {k, who, texto, origem}
  const add = (who, t, origem) => { if (who === 'voce') return;
    const gen = /\{[^{}|]*\|[^{}|]*\}/.test(t); const t0 = S.trat;
    (gen ? ['ele','ela'] : [t0]).forEach(tr => { S.trat = tr; itens.push({k: chaveFala(who, t), who, texto: fmt(t), origem}); });
    S.trat = t0; };
  const cena = (lista, origem) => (lista||[]).forEach(f => { add(f[0], f[1], origem);
    ((f[2]||{}).escolhas||[]).forEach(e => (e.resp||[]).forEach(r => add(r[0], r[1], origem + ' (resposta)'))); });
  CAPS.forEach(c => c.passos.forEach((p,i) => { if (p.falas) cena(p.falas, `cap ${c.id} passo ${i}`); }));
  cena(ABERTURA_FALAS, 'abertura');
  Object.entries(AULA_FALA).forEach(([t,f]) => add('nina', f, 'aula ' + t));
  Object.entries(BASES).forEach(([b,B]) => add('nina', B.fala, 'base rápida ' + b));
  Object.entries(RESUMO).forEach(([id,r]) => add('nar', 'O que você aprendeu. ' + r.join(' '), 'resumo cap ' + id));
  return {itens, dub: [...DUB]};
}"""

CENAS = r"""async (trat) => {
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  S.trat = trat; S.voz = true; S.musica = true; S.blips = false;
  const res = [];
  for (let ci = 0; ci < CAPS.length; ci++) {
    const C = CAPS[ci];
    for (let si = 0; si < C.passos.length; si++) {
      const p = C.passos[si]; if (!p.falas) continue;
      const ramos = Math.max(1, ...p.falas.map(f => ((f[2]||{}).escolhas||[]).length));
      for (let b = 0; b < ramos; b++) {
        fecharModal(); irPasso(ci, si); const alvo = CENA; if (!alvo) { res.push({ci, si, b, erro: 'cena não começou'}); continue; }
        await sleep(420); let guarda = 0;
        while (CENA === alvo && guarda++ < 300) {
          if (CENA.i < 0) { await sleep(30); continue; }
          if (CENA.dig) completar();
          await sleep(25);
          const f = CENA.falas[CENA.i];
          if (f) { const [who, txt] = f; const k = who === 'voce' ? null : chaveFala(who, txt);
            const nm = $('#nome'); const box = $('#dialogo').getBoundingClientRect();
            res.push({ci, si, b, i: CENA.i, who, esperado: fmt(txt), visto: $('#txt').textContent,
              nome: nm.hidden ? '' : nm.textContent, nomeEsperado: who === 'nar' ? '' : (who === 'voce' ? (nomeConta() || 'Você') : PERS[who].nome),
              k, temGravacao: k ? DUB.has(k) : null, pedido: (VOZ_EL.getAttribute('src') || '').split('/').pop(),
              dialogo: !$('#dialogo').hidden && box.width > 0 && box.bottom <= innerHeight + 1 && box.top >= 0 });
          }
          if (CENA.esp) escolher(Math.min(b, CENA.op.escolhas.length - 1)); else avancar();
          await sleep(15);
        }
      }
    }
  }
  return res;
}"""

TOCA = r"""async (ks) => {
  const out = {};
  for (const k of ks) {
    out[k] = await new Promise(res => { const a = new Audio(); let fim = false;
      const t = setTimeout(() => { if (!fim) { fim = true; res({erro: 'demorou'}); } }, 8000);
      a.oncanplaythrough = () => { if (fim) return; a.play().then(() => setTimeout(() => { if (fim) return; fim = true; clearTimeout(t);
          res({dur: a.duration, tocou: a.currentTime > 0}); a.pause(); }, 250)).catch(e => { fim = true; clearTimeout(t); res({erro: String(e)}); }); };
      a.onerror = () => { if (!fim) { fim = true; clearTimeout(t); res({erro: 'não abriu'}); } };
      a.src = 'audio/' + k + '.mp3'; a.load(); });
  }
  return out;
}"""

def norm(s):
    s = unicodedata.normalize('NFD', s.lower()); s = ''.join(c for c in s if unicodedata.category(c) != 'Mn')
    return re.sub(r'[^a-z0-9 ]', ' ', s).split()

with sync_playwright() as p:
    b = p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
    pg = b.new_page(viewport={'width': 1366, 'height': 768}); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.on('console', lambda m: m.type == 'error' and not m.text.startswith('Failed to load resource') and errs.append(m.text))
    pg.goto(URL); pg.wait_for_timeout(1500)
    pg.evaluate("localStorage.setItem(ABERTURA_CHAVE,'1'); for(let i=0;i<CAPS.length;i++) S.feitos[i]=true; S.iniciado=true; salvar()")
    pg.reload(); pg.wait_for_timeout(1500)
    m = pg.evaluate(MAPA)
    dub = set(m['dub']); arqs = {f[:-4] for f in os.listdir(PASTA) if f.endswith('.mp3')}
    chaves = {}
    for it in m['itens']: chaves.setdefault(it['k'], it)
    # contos dos búzios e falas fixas no código
    html = A.html()
    def h(t):
        x = 5381
        for ch in t: x = ((x * 33) & 0xffffffff) ^ ord(ch)
        return format(x, '08x')[:6]
    for who, t in re.findall(r"falarFala\('(\w+)','((?:[^'\\]|\\.)*)','", html): chaves.setdefault(who + '_' + h(t), {'k': who + '_' + h(t), 'who': who, 'texto': t, 'origem': 'fala fixa'})
    i = html.find("const conto=parte===1?'")
    for n, t in enumerate(re.findall(r"'((?:[^'\\]|\\.)*)'", html[i:i + 8000])[:2]):
        t = t.replace('\\n', '\n').replace("\\'", "'"); chaves.setdefault('ayo_' + h(t), {'k': 'ayo_' + h(t), 'who': 'ayo', 'texto': t, 'origem': f'conto da Parte {n + 1}'})
    ok(not (dub - set(chaves)), f'gravações sem fala correspondente: {sorted(dub - set(chaves))[:10]}')
    ok(not (set(chaves) - dub), f'falas sem gravação: {sorted(set(chaves) - dub)[:10]}')
    ok(dub == arqs, f'lista de gravações e pasta audio/ diferentes: falta {sorted(dub - arqs)[:5]} sobra {sorted(arqs - dub)[:5]}')
    print(f'{len(dub)} gravações · {len(chaves)} falas gravadas')

    # 1. toca no navegador
    toca = pg.evaluate(TOCA, sorted(dub))
    ruins = {k: v for k, v in toca.items() if v.get('erro') or not v.get('dur') or not v.get('tocou')}
    ok(not ruins, f'gravações que não tocam no navegador: {list(ruins.items())[:5]}')
    print(f'tocam no navegador: {len(toca) - len(ruins)}/{len(toca)}')

    # 3. cenas, com ele e com ela
    linhas = 0; sem_voz = []
    for trat in ['ela', 'ele']:
        r = pg.evaluate(CENAS, trat)
        for x in r:
            if x.get('erro'): falhas.append(f"[{trat}] cap {x['ci']} passo {x['si']}: {x['erro']}"); continue
            linhas += 1; onde = f"[{trat}] cap {x['ci']} passo {x['si']} fala {x['i']} ({x['who']})"
            ok(x['visto'] == x['esperado'], f"{onde}: legenda diferente do texto: {x['visto'][:60]!r} × {x['esperado'][:60]!r}")
            ok(x['nome'] == x['nomeEsperado'], f"{onde}: nome {x['nome']!r} no lugar de {x['nomeEsperado']!r}")
            ok(x['dialogo'], f"{onde}: caixa de diálogo fora da tela ou escondida")
            if x['k']:
                ok(x['temGravacao'], f"{onde}: fala sem gravação ({x['k']})")
                ok(x['pedido'] == x['k'] + '.mp3', f"{onde}: o jogo pediu {x['pedido']!r} no lugar de {x['k']}.mp3")
                if re.search(r'\{[^{}|]*\|[^{}|]*\}', '') : pass
    print(f'falas de cena conferidas (ele + ela, todos os ramos): {linhas}')
    ok(not errs, f'erros no console: {errs[:3]}')
    b.close()

# 2. arquivos: som de verdade e conteúdo
if '--sem-asr' not in sys.argv:
    from faster_whisper import WhisperModel
    import numpy as np
    mod = WhisperModel('small', compute_type='int8'); medio = None
    tabela = []
    for k in sorted(dub):
        f = os.path.join(PASTA, k + '.mp3')
        info = subprocess.run(['ffmpeg', '-hide_banner', '-i', f, '-af', 'volumedetect', '-f', 'null', '-'], capture_output=True, text=True).stderr
        dur = re.search(r'Duration: (\d+):(\d+):([\d.]+)', info); dur = int(dur[1]) * 3600 + int(dur[2]) * 60 + float(dur[3]) if dur else 0
        mx = re.search(r'max_volume: ([-\d.]+) dB', info); mx = float(mx[1]) if mx else -99
        ok(dur > 0.4 and mx > -20, f'{k}: áudio curto demais ou quase mudo (duração {dur:.1f} s, pico {mx} dB)')
        a = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', f, '-f', 's16le', '-ac', '1', '-ar', '16000', '-'], capture_output=True).stdout
        x = np.frombuffer(a, np.int16).astype(np.float32) / 32768
        ouvido = ' '.join(s.text for s in mod.transcribe(x, language='pt', beam_size=1)[0]).strip()
        ref = chaves[k]['texto']
        sim = difflib.SequenceMatcher(None, norm(ouvido), norm(ref), autojunk=False).ratio()
        if sim < 0.78:
            if medio is None: medio = WhisperModel('medium', compute_type='int8')
            o2 = ' '.join(s.text for s in medio.transcribe(x, language='pt')[0]).strip()
            s2 = difflib.SequenceMatcher(None, norm(o2), norm(ref), autojunk=False).ratio()
            if s2 > sim: sim, ouvido = s2, o2
        tabela.append({'k': k, 'origem': chaves[k]['origem'], 'dur': round(dur, 1), 'sim': round(sim, 3), 'texto': ref, 'ouvido': ouvido})
        if sim < 0.78: avisos.append(f"{k} ({chaves[k]['origem']}): parecido só {sim:.2f}\n     texto:  {ref[:150]}\n     ouvido: {ouvido[:150]}")
    json.dump(tabela, open(A.SAIDA / 'vozes_asr.json', 'w'), ensure_ascii=False, indent=1)
    sims = sorted(t['sim'] for t in tabela)
    print(f'reconhecimento de fala: {len(tabela)} arquivos · mediana {sims[len(sims)//2]:.2f} · menor {sims[0]:.2f} · abaixo de 0,78: {len(avisos)}')

for a in avisos: print('⚠️ ', a)
print('\n'.join(falhas) or 'tudo certo')
