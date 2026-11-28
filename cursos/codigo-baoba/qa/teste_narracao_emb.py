#!/usr/bin/env python3
"""Narrações das aulas 1, 3 e 5 (regravadas em 23/11) tocam do próprio HTML na cópia do site, sem pedir arquivo ao servidor."""
import sys; sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__))); import ambiente as A
from teste_telacheia_cert import abrir
from playwright.sync_api import sync_playwright
falhas = []; ok = lambda c, m: c or falhas.append(m)
with sync_playwright() as p:
    for nav in ['chromium', 'webkit']:
        b = getattr(p, nav).launch(args=['--autoplay-policy=no-user-gesture-required'] if nav == 'chromium' else [])
        pg, f, errs = abrir(b, 390, 844); req = []
        pg.on('request', lambda r: '/audio/' in r.url and req.append(r.url))
        f.click('#abentrar'); f.wait_for_function('!!CENA', timeout=15000); f.evaluate('fimAbertura()'); pg.wait_for_timeout(600)
        for t in ['O que é um algoritmo', 'Operadores', 'Laços de repetição', 'Variáveis e tipos de dados']:
            f.evaluate("S.voz=true; calar()"); req.clear()
            f.evaluate(f"narrarAula({t!r})"); pg.wait_for_timeout(2500)
            st = f.evaluate("({src:VOZ_EL.src.slice(0,30), t:VOZ_EL.currentTime, dur:VOZ_EL.duration, pausa:VOZ_EL.paused})")
            emb = t != 'Variáveis e tipos de dados'
            ok(st['src'].startswith('data:audio/mpeg') == emb, f'[{nav}] {t}: fonte {st["src"]}')
            if emb: ok(st['t'] > 0.5 and st['dur'] > 100, f'[{nav}] {t}: não tocou ({st})'); ok(not req, f'[{nav}] {t}: pediu arquivo ao servidor {req}')
        f.evaluate('calar()'); ok(not [e for e in errs if 'Permission policy' not in e], f'[{nav}] console {errs[:3]}'); pg.close(); b.close()
print('\n'.join(falhas) or 'tudo certo')
