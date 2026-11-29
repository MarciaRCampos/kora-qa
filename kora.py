#!/usr/bin/env python3
"""kora-qa: pipeline de testes dos cursos Kora EduTech.

Uso:
  python kora.py caminho/do/curso            # etapas leitura + navegador
  python kora.py caminho/do/curso --ate completa
  python kora.py caminho/do/curso --so audio
  python kora.py caminho/do/curso --aprovar-certificado

"caminho/do/curso" é a pasta do repositório do curso, com um kora-qa.json
(ver LEIA.md), ou direto o arquivo .html.

Etapas, das rápidas para as lentas. Se uma falhar, as seguintes não rodam:
  leitura    segundos   cenários @leitura do kora-qa
  navegador  minutos    cenários @navegador do kora-qa
  completa   ~1 hora    testes próprios do curso (kora-qa.json → "completa")
  conteudo   segundos   cenários @conteudo do kora-qa (Dicionário do time, regra dos três nomes)
  audio      variável   conferência das gravações (kora-qa.json → "audio")
"""
import argparse, json, os, shutil, subprocess, sys, time, xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
ETAPAS = ['leitura', 'navegador', 'completa', 'conteudo', 'audio']


def config(alvo: Path):
    if alvo.is_file():
        return {'jogo': str(alvo), 'pasta': str(alvo.parent)}
    cfg_arq = alvo / 'kora-qa.json'
    cfg = json.loads(cfg_arq.read_text(encoding='utf-8')) if cfg_arq.exists() else {}
    cfg['jogo'] = str((alvo / cfg.get('jogo', 'index.html')).resolve())
    cfg['pasta'] = str(alvo.resolve())
    return cfg


def etapa_pytest(nome, cfg, saida):
    xml = saida / f'{nome}.xml'
    env = dict(os.environ, KORA_JOGO=cfg['jogo'], KORA_SAIDA=str(saida),
               KORA_EXCECOES=json.dumps(cfg.get('excecoes', {}), ensure_ascii=False),
               KORA_REFS=str(Path(cfg['pasta']) / cfg.get('referencias', 'qa/referencias')))
    r = subprocess.run([sys.executable, '-m', 'pytest', '-q', '-m', nome, '-p', 'no:cacheprovider',
                        f'--junitxml={xml}', '-o', 'junit_family=xunit1'],
                       cwd=RAIZ, env=env, capture_output=True, text=True)
    (saida / f'{nome}.log').write_text(r.stdout + r.stderr, encoding='utf-8')
    res = {'passaram': 0, 'falharam': 0, 'esperando': 0, 'falhas': [], 'esperas': []}
    if xml.exists():
        for tc in ET.parse(xml).iter('testcase'):
            import re as _re
            nome_c = tc.get('name').removeprefix('test_').replace('_', ' ')
            # "a tela tela não tem…[menu]" → "a tela menu não tem…"
            m = _re.match(r'(.*?)\[(.+)\]$', nome_c)
            if m:
                base, par = m.groups()
                nome_c = _re.sub(r'\b(tela|tamanho|nivel)\b \1\b', r'\1 ' + par, base, count=1)
                if nome_c == base: nome_c = f'{base} [{par}]'
            f = tc.find('failure') if tc.find('failure') is not None else tc.find('error')
            s = tc.find('skipped')
            if f is not None:
                res['falharam'] += 1
                msg = (f.get('message') or '').split('\nassert ')[0].replace('AssertionError: ', '')
                res['falhas'].append({'cenario': nome_c, 'motivo': ' '.join(msg.split())[:400]})
            elif s is not None:
                msg = (s.get('message') or '').replace('Skipped: ', '')
                if 'Não se aplica' in msg:
                    res['nao_se_aplica'] = res.get('nao_se_aplica', 0) + 1
                    res.setdefault('pulos', []).append({'cenario': nome_c, 'motivo': msg[:300]})
                else:
                    res['esperando'] += 1; res['esperas'].append({'cenario': nome_c, 'motivo': msg[:300]})
            else:
                res['passaram'] += 1
    res['ok'] = r.returncode in (0, 5) and res['falharam'] == 0
    return res


def etapa_comandos(nome, cfg, saida):
    cmds = cfg.get(nome) or []
    if isinstance(cmds, str): cmds = [cmds]
    if not cmds:
        return {'ok': True, 'pulada': f'o curso não define "{nome}" no kora-qa.json'}
    res = {'ok': True, 'passaram': 0, 'falharam': 0, 'falhas': []}
    env = dict(os.environ, MC_JOGO=cfg['jogo'], KORA_JOGO=cfg['jogo'])
    for c in cmds:
        r = subprocess.run(c, shell=True, cwd=cfg['pasta'], env=env, capture_output=True, text=True)
        log = r.stdout + r.stderr
        (saida / f'{nome}.log').open('a', encoding='utf-8').write(f'$ {c}\n{log}\n')
        if r.returncode == 0: res['passaram'] += 1
        else:
            res['falharam'] += 1; res['ok'] = False
            res['falhas'].append({'cenario': c, 'motivo': ' '.join(log.strip().splitlines()[-3:])[:400]})
    return res


def comparar(historico, atual):
    """Regressão: qualquer etapa com menos cenários passando que na última rodada verde."""
    anteriores = [h for h in historico if h.get('curso') == atual['curso']]
    if not anteriores: return []
    ult = anteriores[-1]; avisos = []
    for e, r in atual['etapas'].items():
        a = ult['etapas'].get(e, {})
        if 'passaram' in r and 'passaram' in a and r['passaram'] < a['passaram']:
            avisos.append(f'{e}: {r["passaram"]} passaram, contra {a["passaram"]} na rodada de {ult["quando"]}')
    return avisos


def relatorio(atual, regressoes, arq):
    L = [f'# Relatório kora-qa — {atual["curso"]}', '', f'{atual["quando"]} · `{atual["jogo"]}`', '']
    L.append('| Etapa | Resultado |'); L.append('|---|---|')
    for e in ETAPAS:
        r = atual['etapas'].get(e)
        if r is None: txt = '— não rodou'
        elif 'pulada' in r: txt = '— ' + r['pulada']
        else:
            txt = ('✅' if r['ok'] else '❌') + f' {r.get("passaram",0)} passaram · {r.get("falharam",0)} falharam'
            if r.get('esperando'): txt += f' · {r["esperando"]} esperando aprovação'
            if r.get('nao_se_aplica'): txt += f' · {r["nao_se_aplica"]} não se aplicam'
        L.append(f'| {e} | {txt} |')
    if regressoes:
        L += ['', '## ⚠️ Regressão', ''] + [f'- {x}' for x in regressoes]
    for e, r in atual['etapas'].items():
        if r.get('falhas'):
            L += ['', f'## Falhas — {e}', ''] + [f'- **{f["cenario"]}** — {f["motivo"]}' for f in r['falhas']]
        if r.get('pulos'):
            L += ['', f'## Não se aplicam a este curso — {e}', ''] + [f'- **{f["cenario"]}** — {f["motivo"]}' for f in r['pulos']]
        if r.get('esperas'):
            L += ['', f'## Esperando aprovação — {e}', ''] + [f'- **{f["cenario"]}** — {f["motivo"]}' for f in r['esperas']]
    arq.write_text('\n'.join(L) + '\n', encoding='utf-8')
    return '\n'.join(L)


def aprovar_certificado(cfg, saida):
    refs = Path(cfg['pasta']) / cfg.get('referencias', 'qa/referencias')
    novos = list((saida / 'certificados').rglob('certificado_*.png'))
    novos = [n for n in novos if not n.stem.endswith('_diferenca')]
    if not novos: sys.exit('Nenhuma imagem gerada ainda: rode a etapa navegador primeiro.')
    for n in novos:
        amb = os.environ.get('KORA_AMBIENTE') or ('github' if os.environ.get('GITHUB_ACTIONS') else 'local')
        dest = refs / n.parent.name / amb / n.name; dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(n, dest); print('aprovada:', dest)


def main():
    ap = argparse.ArgumentParser(description='Pipeline de testes dos cursos Kora EduTech')
    ap.add_argument('curso', type=Path)
    ap.add_argument('--ate', choices=ETAPAS, default='navegador')
    ap.add_argument('--so', choices=ETAPAS)
    ap.add_argument('--aprovar-certificado', action='store_true',
                    help='copia as imagens do último certificado gerado como as novas referências aprovadas')
    a = ap.parse_args()
    cfg = config(a.curso)
    saida = Path(os.environ.get('KORA_SAIDA') or Path(cfg['pasta']) / 'qa' / 'saida' / 'kora-qa')
    saida.mkdir(parents=True, exist_ok=True)
    if a.aprovar_certificado: return aprovar_certificado(cfg, saida)

    etapas = [a.so] if a.so else ETAPAS[:ETAPAS.index(a.ate) + 1]
    atual = {'curso': Path(cfg['pasta']).name, 'jogo': cfg['jogo'],
             'quando': datetime.now().strftime('%d/%m/%Y %H:%M'), 'etapas': {}}
    for e in etapas:
        t0 = time.time(); print(f'▶ {e}…', flush=True)
        r = etapa_pytest(e, cfg, saida) if e in ('leitura', 'navegador', 'conteudo') else etapa_comandos(e, cfg, saida)
        r['segundos'] = round(time.time() - t0); atual['etapas'][e] = r
        print(f'  {"ok" if r["ok"] else "FALHOU"} em {r["segundos"]} s', flush=True)
        if not r['ok']: break

    hist_arq = Path(cfg['pasta']) / 'qa' / 'kora-qa-historico.json'
    historico = json.loads(hist_arq.read_text(encoding='utf-8')) if hist_arq.exists() else []
    regressoes = comparar(historico, atual)
    verde = all(r['ok'] for r in atual['etapas'].values()) and not regressoes
    if verde:
        historico.append(atual); hist_arq.parent.mkdir(parents=True, exist_ok=True)
        hist_arq.write_text(json.dumps(historico[-50:], ensure_ascii=False, indent=1), encoding='utf-8')
    print('\n' + relatorio(atual, regressoes, saida / 'relatorio.md'))
    print(f'\nRelatório: {saida / "relatorio.md"}')
    sys.exit(0 if verde else 1)


if __name__ == '__main__':
    main()
