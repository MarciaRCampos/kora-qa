#!/usr/bin/env python3
"""Progresso salvo antes das aulas guiadas continua valendo (26/11/2026): quem terminou fases continua com elas feitas,
e quem estava no meio de um capítulo que ganhou aula guiada volta ao mesmo passo (não pula nem repete nada)."""
import sys, json; sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__))); import ambiente as A
from teste_telacheia_cert import abrir
from playwright.sync_api import sync_playwright
falhas = []; ok = lambda c, m: c or falhas.append(m)
ANTIGA = A.DADOS / 'estrutura-antes-guia.json'   # passos da versão de 23/11, sem aula guiada
CASOS = [  # (descrição, cap, passo salvo na versão antiga)
    ('no meio do cap 1, no 1º robô', 1, 3), ('no meio do cap 1, no código', 1, 6), ('no começo do cap 1 (cena)', 1, 0),
    ('no meio do cap 2', 2, 3), ('no meio do cap 3, no apagão', 3, 6), ('no meio do cap 4, no robô', 4, 3), ('no meio do cap 5, no código', 5, 5), ('no meio do cap 6', 6, 2), ('no meio do cap 7', 7, 3), ('no meio do cap 8, no interrogatório', 8, 1), ('no meio do cap 8, na aula', 8, 5), ('no meio do cap 10', 10, 2), ('no meio do cap 11', 11, 2), ('no meio do cap 12', 12, 2), ('no meio do cap 13', 13, 2), ('no meio do cap 14 (ainda sem aula guiada)', 14, 2)]
with sync_playwright() as p:
    b = p.chromium.launch()
    velho = json.loads(ANTIGA.read_text(encoding='utf-8'))['passos']   # estrutura antiga dos capítulos
    for desc, ci, pi in CASOS:
        S = {"nome": "", "trat": "ela", "cap": ci, "passo": pi, "feitos": {"0": True} if ci == 1 else {"0": True, "1": True},
             "est": {"n1": 3}, "buzios": [0], "progs": {}, "codigos": {}, "okex": {"c1a": True}, "port": {"atual": None, "etapa": 0, "codigo": "", "feitos": [], "entregas": {}, "gh": {}},
             "prova": {}, "iniciado": True, "voz": False, "pontos": 120}
        pg, f, errs = abrir(b, 390, 844, inicial={'mg_codigo_baoba_v3': json.dumps(S), 'baoba_x': '1'})
        f.wait_for_function('typeof S!=="undefined"'); pg.wait_for_timeout(500)
        st = f.evaluate("({cap:S.cap, passo:S.passo, feitos:S.feitos, okex:S.okex, est:S.est, pontos:S.pontos, guias:S.guias, t:CAPS[S.cap].passos.map(p=>p.t+'|'+(p.titulo||p.nivel||p.lista||''))[S.passo]})")
        ok(st['t'] == velho[ci][pi], f'{desc}: passo salvo virou "{st["t"]}", era "{velho[ci][pi]}"')
        ok(st['feitos'].get('0') and (ci == 1 or st['feitos'].get('1')), f'{desc}: perdeu fase concluída {st["feitos"]}')
        ok(st['okex'].get('c1a') and st['est'].get('n1') == 3 and st['pontos'] == 120, f'{desc}: perdeu exercícios, estrelas ou pontos')
        # abrir o mapa e continuar leva ao mesmo passo
        f.evaluate("document.querySelector('#telas').innerHTML=''; abrirMapa()"); pg.wait_for_timeout(600)
        f.evaluate(f"iniciarCap({ci})"); pg.wait_for_timeout(1500)
        t2 = f.evaluate("CAPS[S.cap].passos.map(p=>p.t+'|'+(p.titulo||p.nivel||p.lista||''))[S.passo]")
        ok(t2 == velho[ci][pi] or (pi == 0), f'{desc}: ao continuar, abriu "{t2}"')
        # recarregar não desloca de novo
        salvo = f.evaluate("localStorage.getItem('mg_codigo_baoba_v3')")
        pg.close()
        pg, f, errs2 = abrir(b, 390, 844, inicial={'mg_codigo_baoba_v3': salvo, 'baoba_x': '1'})
        f.wait_for_function('typeof S!=="undefined"'); pg.wait_for_timeout(500)
        t3 = f.evaluate("CAPS[S.cap].passos.map(p=>p.t+'|'+(p.titulo||p.nivel||p.lista||''))[S.passo]")
        ok(t3 == t2, f'{desc}: depois de sair e entrar, o passo mudou de "{t2}" para "{t3}"')
        ok(not errs and not errs2, f'{desc}: console {(errs+errs2)[:3]}')
        pg.close()
    b.close()
print('\n'.join(falhas) or 'tudo certo')
