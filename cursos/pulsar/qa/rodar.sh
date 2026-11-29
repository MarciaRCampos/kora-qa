#!/usr/bin/env bash
# Roda os testes próprios do Pulsar de qualquer pasta.
# Uso: KORA_JOGO=<caminho do HTML> [KORA_ARQUIVOS=<pasta com audio/ e videos/>] bash rodar.sh [rapido|tudo]
set -u
QA="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
: "${KORA_JOGO:?Defina KORA_JOGO com o caminho do HTML do Pulsar}"
export KORA_JOGO="$(cd "$(dirname "$KORA_JOGO")" && pwd)/$(basename "$KORA_JOGO")"
if [ -n "${KORA_ARQUIVOS:-}" ]; then export KORA_ARQUIVOS="$(cd "$KORA_ARQUIVOS" && pwd)"; fi
RAPIDO="checar teste_guia_tela teste_aula_guiada_sair teste_site"
TUDO="$RAPIDO teste_botoes teste_jogo_inteiro"
falhou=0
for t in $([ "${1:-rapido}" = tudo ] && echo "$TUDO" || echo "$RAPIDO"); do
  echo "== $t"
  saida="$(python3 "$QA/$t.py" 2>&1)"; cod=$?
  echo "$saida" | grep -E "^(FALHA|ERRO|❌)" | head -n 15
  echo "$saida" | tail -n 4
  ult="$(echo "$saida" | tail -n 1)"
  if [ $cod -ne 0 ] || ! echo "$ult" | grep -qE "^tudo certo|^0 erro"; then echo "   ^ FALHOU"; falhou=1; fi
done
exit $falhou
