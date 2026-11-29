#!/usr/bin/env bash
# Roda os testes próprios da Operação QueryZero (grátis ou Avançado) de qualquer pasta.
# Uso: KORA_JOGO=<arquivo do jogo> bash rodar.sh [rapido|tudo|audio]
# A edição sai do próprio arquivo (window.QZ_EDICAO). Um teste passa se sair com código 0,
# terminar com "0 falhas" (ou "0 erro(s)") e nenhuma linha de resumo tiver falhas.
set -u
QA="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
: "${KORA_JOGO:?Defina KORA_JOGO com o caminho do arquivo do jogo (ex.: ../queryzero/dist/operacao-queryzero.html)}"
export KORA_JOGO="$(cd "$(dirname "$KORA_JOGO")" && pwd)/$(basename "$KORA_JOGO")"
ED="$(grep -oE 'window\.QZ_EDICAO = "[a-z]+"' "$KORA_JOGO" | head -n1 | grep -oE '"[a-z]+"' | tr -d '"')"
ED="${KORA_EDICAO:-${ED:-gratis}}"
RAPIDO="checar t1_fluxo t2_cert t3_final"
TUDO="$RAPIDO t4_links t5_visual t10_botoes:1366x768 t10_botoes:390x844 t10_botoes:844x390 t10_botoes:740x360 t11_extra t12_verif t13_guia"
AUDIO="t14_vozaula"
case "${1:-rapido}" in tudo) LISTA="$TUDO";; audio) LISTA="$AUDIO";; *) LISTA="$RAPIDO";; esac
echo "Edição: $ED · jogo: $KORA_JOGO"
falhou=0
for item in $LISTA; do
  t="${item%%:*}"; arg=""; [ "$item" != "$t" ] && arg="${item#*:}"
  echo "== $t $ED $arg"
  if [ "$t" = checar ]; then saida="$(python3 "$QA/checar.py" "$KORA_JOGO" 2>&1)"; cod=$?
  else saida="$(python3 "$QA/$t.py" "$ED" $arg 2>&1)"; cod=$?; fi
  echo "$saida" | grep -E "FALHA|falhas|erro\(s\)|❌" | tail -n 12
  if [ $cod -ne 0 ] || ! echo "$saida" | grep -qE "(^| )0 falhas$|^0 erro\(s\)" || echo "$saida" | grep -qE " [1-9][0-9]* falhas$"; then
    echo "   ^ FALHOU (código $cod)"; echo "$saida" | tail -n 5; falhou=1
  fi
done
exit $falhou
