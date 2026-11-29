# Operação QueryZero — testes próprios do curso

Cópia de `qa/checar.py` e `qa/site/*.py` do repositório do jogo (MarciaRCampos/queryzero), ajustada para rodar de qualquer pasta.
A mesma pasta serve às duas edições: `cursos/operacao-queryzero/` (grátis, fases 1–80) e
`cursos/operacao-queryzero-avancado/` (Avançado, fases 81–115). A edição sai do próprio arquivo do jogo (`window.QZ_EDICAO`).

- O jogo vem da variável `KORA_JOGO`: o arquivo que vai para o site (`dist/operacao-queryzero.html` ou `dist/operacao-queryzero-avancado.html`).
- Ninguém precisa abrir servidor à mão: `qa/ambiente.py` sobe um servidor local numa porta livre, com CORS, que serve
  a cópia da página do site (`site-sim.html`), o jogo, `videos/` e `aulas/` (as vozes das aulas guiadas, em `audio/aulas/` do repositório do jogo).
- Capturas e JSON vão para `KORA_SAIDA`, ou para `qa/saida/` (fora do git).

## Rodar

```bash
pip install -r requirements.txt          # na raiz do kora-qa
python -m playwright install chromium

export KORA_JOGO=../queryzero/dist/operacao-queryzero.html
bash cursos/operacao-queryzero/qa/rodar.sh          # rápido (~5 min): verificador, fluxo, certificado, final
bash cursos/operacao-queryzero/qa/rodar.sh tudo     # + links, visual, botões nos 4 tamanhos, extras, verificação, aulas guiadas
bash cursos/operacao-queryzero/qa/rodar.sh audio    # vozes das aulas guiadas (t14)
```

Cada script também roda sozinho: `python3 cursos/operacao-queryzero/qa/t1_fluxo.py gratis` (ou `avancado`).
Passa quando termina com "0 falhas" (o verificador: "0 erro(s)").

| Teste | O que confere |
|---|---|
| `checar.py` | verificador do curso: fases, soluções, dicas, aulas guiadas, falas e vozes |
| `t1_fluxo` | abertura, vídeo, cadeados, respostas, progresso, prova rápida, Voltar/Esc |
| `t2_cert` | projetos, certificados, downloads, sem nome, entrevista |
| `t3_final` | final do curso nos 4 tamanhos |
| `t4_links` | links com o site atual e com o ajuste de sandbox proposto |
| `t5_visual` | telas nos 4 tamanhos, reduzir movimento, som |
| `t10_botoes` | clica em todos os botões num tamanho de tela |
| `t11_extra` | tela cheia, créditos, música e voz embutida |
| `t12_verif` | QR e página de verificação, tela cheia |
| `t13_guia` | todas as aulas guiadas nos 4 tamanhos e progresso antigo |
| `t14_vozaula` | vozes das aulas guiadas (etapa audio) |

`cmp.py` e `shot_dica.py` são ferramentas de conferência (comparar o certificado em canvas com o HTML, fotografar a dica), fora da bateria.
