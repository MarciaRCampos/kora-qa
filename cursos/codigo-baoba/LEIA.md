# Código Baobá — testes próprios do curso

Cópia da pasta `qa/` do Código Baobá, ajustada para rodar de qualquer pasta.

- O jogo vem da variável `KORA_JOGO` (caminho do `index.html`, ou da pasta dele; pode ser relativo à pasta de onde se roda).
- Ninguém precisa abrir servidor à mão: `qa/ambiente.py` sobe um servidor local numa porta livre, com CORS,
  que serve a pasta do jogo (`audio/`, `videos/`, `pyodide/`...) e, em `/_qa/`, as cópias da página do site geradas pelos testes.
- Capturas, JSON e páginas geradas vão para `KORA_SAIDA`, ou para `qa/saida/` (fora do git).
- `qa/dados/estrutura-antes-guia.json`: passos de cada capítulo na versão de 23/11/2026, antes das aulas guiadas
  (usado por `teste_migra_guia.py` para conferir que ninguém perde o progresso).

## Rodar

```bash
pip install -r requirements.txt          # na raiz do kora-qa
pip install pillow numpy opencv-python   # usados por teste_compartilhar e teste_telacheia_cert
python -m playwright install chromium webkit

export KORA_JOGO=../codigo-baoba/index.html
bash cursos/codigo-baoba/qa/rodar.sh          # rápido (~8 min): verificador, soluções, 4 tamanhos, site, final, migração, narração
bash cursos/codigo-baoba/qa/rodar.sh tudo     # + certificado, dicas, aulas guiadas, tela cheia, recomeçar, compartilhar
python3 cursos/codigo-baoba/qa/teste_vozes.py --sem-asr      # gravações (com reconhecimento de fala: sem --sem-asr, precisa de faster-whisper)
python3 cursos/codigo-baoba/qa/teste_botoes.py 390 844       # clica em todos os botões num tamanho de tela
```

Cada script também roda sozinho: `python3 cursos/codigo-baoba/qa/checar.py`. Sai "tudo certo" (ou "0 erro(s)") quando passa.

Não entram no repositório: capturas, gravações, páginas geradas (`_site_*.html`) e caches.
