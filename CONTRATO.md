# Contrato do painel de testes — `window.__KORA_QA__` (versão 1)

Todo curso da Kora expõe este objeto. Os testes do kora-qa só falam com ele, por
isso servem a qualquer curso sem conhecer os nomes internos do jogo.

- O aluno não vê nada: o painel não desenha, não toca som nem salva sozinho.
- O jogo não depende dele: apagar o painel não muda o funcionamento.
- Fica no fim do último `<script>`, depois que o jogo terminou de montar.
- Mudou o formato? Sobe `contrato` e atualiza este documento e os passos.

| Membro | O que devolve ou faz |
|---|---|
| `contrato` | número da versão deste contrato (`1`) |
| `curso` | nome do curso, como no certificado |
| `chave` | chave do `localStorage` (padrão `mg_<jogo>_v<n>`) |
| `telas()` | lista `{id, titulo?}` de todas as telas que `irPara` abre: `inicio`, `menu`, `relampago`, `final`, `certificado`, `entrevista` e `capitulo:<n>` (ou `fase:<n>`, `projeto:<id>` — o que o curso tiver) |
| `telas()` (exceções) | curso sem entrevista simulada por decisão da Márcia não lista `entrevista` e registra o motivo no `kora-qa.json` (`"excecoes": {"entrevista": "<motivo>"}`), senão o cenário falha; curso sem modo relâmpago não lista `relampago`. Os cenários dessas telas passam a "não se aplica". Opcional: `entrevista:pergunta`, que abre direto a primeira pergunta da entrevista com as alternativas na tela (use quando a entrevista não tem cartão de aviso com o botão `#next`) |
| `irPara(id)` | abre a tela, limpando a anterior como o próprio jogo faz (sem botão herdado, sem janela por cima) |
| `progressoCompleto()` | marca tudo como concluído e salva |
| `progressoZerado()` | apaga o progresso salvo |
| `estado()` | cópia do progresso (`done` = lista do que foi concluído) |
| `perguntas()` | todas as perguntas de prova, quiz, chefe e entrevista: `{origem, tipo, texto, opcoes:[texto], certa:<índice em opcoes>}` |
| `opcoesNaTela()` | para a pergunta aberta agora, o índice original de cada botão, na ordem da tela |
| `textos.avisoSimulacao`, `textos.parecerSimulacao` | os textos exatos da entrevista simulada |
| `falas()` | chaves de todas as falas gravadas |
| `tocar(chave)` | toca uma fala pelo player do jogo |
| `falasTocadas()` | chaves das falas que o jogo começou a dizer desde que abriu, na ordem e com repetições, com a voz ligada ou não (fala sem chave entra pelo texto). Usado pelo cenário "Cada fala toca uma vez" (30/11/2026). Sem ela, o cenário fica esperando o curso, sem reprovar |
| marca `data-kora-qa="revela"` | em todo botão que só revela algo na mesma tela, sem trocar de passo: "Ver a resposta", "Dica", "Revelar". Tocar nele não pode repetir a fala que já tocou |
| `revelacoes()` | opcional: lista `{id, titulo?}` dos lugares com botão de revelar que `telas()` não alcança (ex.: um quadro no meio da aula guiada). `irPara(id)` abre o lugar com o botão na tela e a fala do lugar já tocada. Ex.: `revela:<capítulo>:<quadro>` |
| `certificado(nivel)` | elemento do certificado do nível, com nome fixo `Nome de Teste` e dados de teste completos: nos níveis que pedem projeto, projetos fictícios (2 no Avançado, 3 no Portfólio completo), para a foto mostrar a lista de projetos |
| marca `data-kora-qa="certificado"` | no elemento da página onde o jogo mostra o certificado (a "moldura"). A foto do teste usa a largura e a posição que o certificado tem ali. Sem a marca, o teste procura `#certBox` e, por último, usa a página inteira, o que pode deixar a foto mais larga que no jogo |
| `niveisCertificado()` | níveis que o curso emite (ex.: `['intermediario']`) |

## Dicionário do time (regra dos três nomes, 29/11/2026)

Usado pela etapa `conteudo`. Todo conceito técnico aparece com a metáfora (quando houver),
o nome oficial (como na documentação) e o jeito que o time fala no mercado, inclusive os
verbos aportuguesados ("commitar", "mergear", "dar push"), que também entram nos textos das aulas.

| Membro | O que devolve ou faz |
|---|---|
| `dicionario()` | lista `{oficial, mercado:[…], metafora?, explicacao, apresentadoEm}`. `oficial`: o nome da documentação ("staging area"). `mercado`: como o time fala ("dar stage", "stagear"). `explicacao`: definição simples, de uma ou duas frases. `apresentadoEm`: o `onde` do texto em que o termo é explicado pela primeira vez |
| `textosEmOrdem()` | todos os textos que o aluno lê, na ordem do curso: `{onde, texto}` (falas, aulas, perguntas, alternativas, dicas) |
| tela `dicionario` | `telas()` lista `dicionario` e `irPara('dicionario')` abre o Dicionário do time, que o aluno também abre pelo jogo |

Cursos com projetos de portfólio acrescentam `projetos()` e `irPara('projeto:<id>')`
quando os cenários de projeto entrarem (versão 2).
