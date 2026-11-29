# Pulsar: Primeiro Prompt — testes próprios do curso

Cópia dos testes próprios do Pulsar, ajustada para rodar de qualquer pasta (sem portas, caminhos ou Chrome fixos).

- O jogo vem de `KORA_JOGO` (o arquivo do site, `pulsar-pasta.html`; pode ser relativo à pasta de onde se roda).
- As vozes e vídeos da versão em pasta vêm de `KORA_ARQUIVOS` (pasta com `audio/` e `videos/`, a mesma de `arquivosBase` no site).
- `qa/ambiente.py` sobe um servidor local numa porta livre, com CORS: serve o jogo, os arquivos em `/_arq/` e, em `/_qa/`,
  a cópia da página /jogar do site (iframe com sandbox, endereço blob, objeto do site e shim de progresso).
- Capturas e páginas geradas vão para `KORA_SAIDA`, ou para `qa/saida/` (fora do git).

| Teste | Origem | O que confere |
|---|---|---|
| `checar.py` | `pulsar_qa/checar.py` | verificador do curso (provas, quizzes, resumos, chaves de áudio, dicas, console) |
| `teste_guia_tela.py` | `guia/tela.py` | as 11 aulas guiadas nos 4 tamanhos |
| `teste_aula_guiada_sair.py` | novo (29/11/2026) | Esc e Voltar no meio da digitação da aula guiada: console limpo e volta ao diário |
| `teste_site.py` | `tsf_pasta.py` | final, certificado, baixar/copiar/compartilhar, LinkedIn e próxima missão dentro da cópia do site (Chromium e WebKit) |
| `teste_botoes.py` | `test_botoes.py` | clica em todos os botões, abertura, Som/M, Esc, Voltar |
| `teste_jogo_inteiro.py` | `test_fin.py` | joga os 3 projetos do início ao fim e recarrega |
| `fotos_certificados.py` | novo | fotos dos 2 níveis que o Pulsar emite (Avançado e Portfólio completo) × 4 tamanhos, só para conferir (não aprova nada) |

## Rodar

```bash
export KORA_JOGO=../pulsar_site/pulsar-pasta.html KORA_ARQUIVOS=../pulsar_site/site/jogos/pulsar
bash cursos/pulsar/qa/rodar.sh          # rápido: verificador, aulas guiadas, site
bash cursos/pulsar/qa/rodar.sh tudo     # + botões e jogo inteiro
```

Cada script roda sozinho e termina com "tudo certo" (ou "0 erro(s)") quando passa.
