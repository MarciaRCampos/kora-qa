#!/usr/bin/env python3
"""Roda no Python do jogo (Pyodide) todas as soluções (têm que passar) e todos os códigos iniciais (têm que falhar),
dos exercícios e das entregas de projeto, com as mesmas regras exige/proibido do botão Testar."""
from playwright.sync_api import sync_playwright
import ambiente as A   # jogo (KORA_JOGO), servidor local e pasta de saída
JS = r"""async () => {
  PY.iniciar(); for(let i=0;i<600&&PY.estado!=='pronto';i++){ if(PY.estado==='falhou') return {erro:'python não carregou'}; await new Promise(r=>setTimeout(r,250)); }
  const regras=(ex,cod)=>(ex.exige||[]).every(([re])=>new RegExp(re).test(cod)) && !(ex.proibido||[]).some(([re])=>new RegExp(re).test(cod));
  const passa=async(ex,cod)=>{ if(!regras(ex,cod)) return false; const r=await PY.rodar(cod,ex.testes,'testar'); return !!(r.testes&&r.testes.every(t=>t.ok)); };
  const out=[];
  for(const [k,l] of Object.entries(EX)) for(const ex of l){ out.push([ex.id, await passa(ex,ex.solucao), await passa(ex,ex.inicial)]); }
  for(const [k,P] of Object.entries(PROJ)){ let antes='';
    for(const ex of P.etapas){ out.push([k+' '+ex.id, await passa(ex,antes+ex.solucao), await passa(ex,antes+ex.inicial)]); antes+=ex.solucao+'\n\n'; } }
  return {out};
}"""
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(); pg.goto(A.URL); pg.wait_for_timeout(1000)
    r = pg.evaluate(JS); b.close()
if 'erro' in r: print(r['erro']); raise SystemExit(1)
ruins = [f'{i}: solução falha' for i, s, _ in r['out'] if not s] + [f'{i}: código inicial passa sem mudar nada' for i, _, c in r['out'] if c]
print(f"{len(r['out'])} itens"); print('\n'.join(ruins) or 'tudo certo')
