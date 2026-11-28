#!/usr/bin/env bash
# Roda os testes do Código Baobá de qualquer pasta.
# Uso: KORA_JOGO=<caminho do index.html> bash rodar.sh [rapido|tudo]
set -u
QA="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
: "${KORA_JOGO:?Defina KORA_JOGO com o caminho do index.html do Código Baobá}"
export KORA_JOGO="$(cd "$(dirname "$KORA_JOGO")" && pwd)/$(basename "$KORA_JOGO")"
RAPIDO="checar teste_solucoes teste_geral teste_site teste_final teste_migra_guia teste_narracao_emb"
TUDO="$RAPIDO teste_base teste_cert teste_dicas_tela teste_guia_tela teste_telacheia_cert teste_recomecar teste_compartilhar"
falhou=0
for t in $([ "${1:-rapido}" = tudo ] && echo "$TUDO" || echo "$RAPIDO"); do
  echo "== $t"
  saida="$(python3 "$QA/$t.py" 2>&1)"; cod=$?
  echo "$saida" | tail -n 4
  ult="$(echo "$saida" | tail -n 1)"
  if [ $cod -ne 0 ] || ! echo "$ult" | grep -qE "^tudo certo|^0 erro"; then echo "   ^ FALHOU"; falhou=1; fi
done
exit $falhou
