# kora-qa — pipeline de testes dos cursos Kora EduTech

Um comando roda os testes de qualquer curso, das etapas rápidas para as lentas.
As regras da Kora estão escritas em português, em `funcionalidades/*.feature`
(BDD com Gherkin): dá para ler e conferir sem abrir o Python.

## Rodar

```bash
pip install -r requirements.txt
python -m playwright install chromium

python kora.py ../missao-commit                      # leitura + navegador (padrão)
python kora.py ../missao-commit --ate completa       # + testes próprios do curso
python kora.py ../missao-commit --so audio           # só as gravações
python kora.py ../missao-commit --aprovar-certificado
```

O relatório sai em `<curso>/qa/saida/kora-qa/relatorio.md`. Sai com código 1 se
alguma etapa falhar ou se houver regressão.

## Etapas

| Etapa | Tempo | O que roda | Quando |
|---|---|---|---|
| leitura | segundos | cenários `@leitura` | a cada commit (hook) |
| navegador | ~2 min | cenários `@navegador`, inclusive "Cada fala toca uma vez" (botão de revelar não repete fala) | a cada push (GitHub Actions) |
| completa | ~1 h | comandos `completa` do `kora-qa.json` do curso | antes de publicar |
| conteudo | segundos | cenários `@conteudo`: Dicionário do time (regra dos três nomes) | antes de publicar, quando o curso já tem dicionário |
| audio | variável | comandos `audio` do `kora-qa.json` | quando uma gravação mudar |

Se uma etapa falha, as seguintes não rodam. **Sem relatório verde, nada vai para o site.**

## Regressão

Cada rodada verde fica em `<curso>/qa/kora-qa-historico.json`. Se uma etapa
passar com menos cenários que na última rodada verde, o relatório acusa
regressão e o pipeline falha, mesmo sem nenhum teste vermelho.

## Certificado

A etapa navegador fotografa o certificado de cada nível nos 4 tamanhos de tela,
com data, código e QR cobertos, e compara com as imagens aprovadas em
`<curso>/qa/referencias/`. Na primeira vez não há imagem aprovada: os cenários
ficam "esperando aprovação" e as fotos vão para `qa/saida/kora-qa/certificados/`.
Depois de conferir as fotos com a prévia aprovada, rode `--aprovar-certificado`.

Cada ambiente desenha as letras com uma suavização um pouco diferente, então há
uma referência por ambiente: `qa/referencias/<curso>/local/` e
`qa/referencias/<curso>/github/` (escolhida por `GITHUB_ACTIONS`, ou forçada com
`KORA_AMBIENTE`). Para aprovar as do GitHub, baixe o artefato `relatorio-kora-qa`
da execução e copie as fotos de `certificados/` para a pasta `github/`.

## Ligar um curso novo

1. Pôr o painel `window.__KORA_QA__` no jogo (ver `CONTRATO.md`).
2. Criar `kora-qa.json` na raiz do repositório do curso:
   ```json
   {"jogo": "index.html", "referencias": "qa/referencias",
    "completa": ["bash qa/rodar.sh"], "audio": [],
    "excecoes": {"entrevista": "motivo, se o curso não tiver entrevista simulada"}}
   ```
3. Copiar `modelos/.github/workflows/kora-qa.yml` e `modelos/hooks/pre-commit`.

## Regras que continuam valendo

- **TDD para defeitos:** achou um defeito, primeiro escreva o cenário que falha,
  depois corrija. Todo defeito que escapou vira cenário.
- **Falso positivo se corrige na regra, não desligando o teste.** Ex.: "github.io"
  aparece nas aulas do Missão Commit; o cenário passou a olhar só links de verdade.
- **Antes de registrar um defeito, isolar:** reproduzir num teste mínimo.

## Licenças

`vendor/axe.min.js` é o axe-core (Deque Systems), licença MPL-2.0, em
`vendor/axe-LICENSE.txt`. Usado só nos testes; não vai para os jogos.
