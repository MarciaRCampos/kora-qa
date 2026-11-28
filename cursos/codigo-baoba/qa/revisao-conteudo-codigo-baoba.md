# Revisão de conteúdo — Código Baobá (Lógica de Programação)

Data: 14/11/2026 (seção 5: 15/11/2026; seção 6: 17/11/2026). Critérios: claude/instrucoes-criacao-cursos-jogos.md e instruções do projeto. Lido como aluno iniciante.

## 1. Mapa de conceitos por fase

| Fase | Conceitos | Prática |
|---|---|---|
| Abertura | Salvador, Baobá Tech, Mestre Ayo, Bit, a missão (Black Friday), "algoritmo" | — |
| Prólogo | Missão, Baobá Tech (Salvador), Mestre Ayo | — |
| Dia 1 · Algoritmos | algoritmo (precisão, ordem, fim), programa, Portugol × Python, print | ordenar receita, robô n1–n2, quiz, 3 códigos |
| Dia 2 · Variáveis | variável, atribuição (<- / =), tipos inteiro/real/texto/lógico, ponto decimal, int/float/str, input()/leia | classificar tipos, teste de mesa, quiz, 4 códigos |
| Dia 3 · Operadores | + − * / // %, precedência, == != > < >= <=, e/ou/não | V ou F, quiz, 3 códigos, apagão |
| Dia 4 · Decisões | se/senão, senão se (elif), indentação, valor de fronteira | quiz, robô, 3 códigos |
| Dia 5 · Repetição | para/for + range, enquanto/while, loop infinito, break/interrompa | robôs, teste de mesa, 4 códigos |
| Dia 6 · Listas | lista, índice 0, índice negativo, len, for item in lista, append, sum, IndexError | prateleira, quiz, 3 códigos |
| Dia 7 · Funções | def, parâmetro, return × print, função que chama função | robô, prever saída, quiz, 3 códigos |
| Madrugada · Depuração | reproduzir/isolar/prevenir, teste de mesa, comentário como regra, try/except ValueError | interrogatório, caça ao bug, 4 códigos |
| Black Friday | revisão geral + entrevista simulada (3 opções) | quiz, robô, portfólio |
| Semana 1 · Textos | string, índice, fatia, upper/lower/replace/split, f-string, for letra in, in | V ou F, prateleira, 3 códigos, quiz (+1 revisão do Dia 5) |
| Semana 2 · Dicionários | chave: valor, ler/criar/mudar, in, items(), CSV com split, with open, strip, desempacotar, KeyError | teste de mesa, 3 códigos, quiz (+1 revisão do Dia 6) |
| Semana 3 · Matrizes | lista de listas, m[l][c], laço aninhado, linhas × colunas | robô, teste de mesa, 3 códigos, quiz (+1 revisão do Dia 7) |
| Semana 4 · Busca e ordenação | busca linear, binária (log₂ n), bolha (~n²/2), a, b = b, a, cópia lista[:], sorted | jogo da binária, bolha, 3 códigos, quiz (+1 revisão da Semana 2) |
| Semana 5 · Recursão | caso base, passo recursivo, pilha, RecursionError, lista[1:] | teste de mesa, 3 códigos, caça ao bug, quiz, entrevista simulada de efetivação, portfólio, certificado |

Todo capítulo (1–8 e 10–14) termina com o cartão narrado "O que você aprendeu". Desde 17/11, toda aula é narrada pela Nina.

Projetos: Frete (funções, operadores, if, listas, for) · Vendas (strings, split, CSV, dicionários) · Estoque (listas, for, if, funções, índices). Os 9 passos de projeto usam só o que já foi ensinado e todas as soluções passam nos testes.

## 2. Problemas encontrados (corrigidos)

| Onde | Problema | Correção |
|---|---|---|
| Dia 1 aula | Portugol e Python apareciam sem explicação; andar() parecia comando real | Parágrafo novo explicando pseudocódigo e Python, e que os comandos do Bit só existem no jogo |
| Dia 1 aula | Definição de algoritmo quase igual à de um site (valorfinal.com.br) | Reescrita com palavras próprias (também no resumo e no "Por quê?") |
| Dia 2 aula | Ponto decimal sem aviso; str() usado no Dia 8 sem ter sido ensinado | Fatos novos: "Ponto, não vírgula" e "Converter" (int, float, str) |
| Dia 3 aula | Sem precedência; // usado na Semana 4 sem ensino | Fatos novos: "Ordem das contas" e "Divisão inteira" |
| Dia 4 aula | elif cobrado no exercício "O boletim" sem exemplo antes | Parágrafo, fatos e exemplo resolvido (temperatura) em Portugol e Python |
| Dia 4 Portugol | "senao se" numa linha não existe no VisuAlg | Exemplo virou se dentro do senão, com nota explicando |
| Dia 6 aula | Exercícios usavam for item in lista, append e sum sem ensino | Parágrafo, 3 fatos e exemplo no código |
| Dia 7 aula | Faltava o erro comum print × return | Fatos: parâmetro, return, erro comum |
| Dia 8 aula | f-string usada antes de ser ensinada (só aparece na Semana 1) | Trocada por "Faltam " + str(dias) + " dias. Bora!" |
| Semana 1 aula | for letra in texto e operador in cobrados sem ensino | 2 fatos novos |
| Semana 2 aula | with open, strip(), items() e desempacotar sem explicação; faltava KeyError | Parágrafo explicando cada um e fatos "Percorrer" e "Erro comum" |
| Semana 4 aula | Bolha "cerca de n²" (o certo é ~n²/2 comparações); a, b = b, a e lista[:] sem explicação | Corrigido; fatos "Duas de uma vez" e "Cópia" |
| Semana 5 aula | lista[1:] em lista sem explicação | Fato "Lista menor" |
| Semana 5 quiz | Explicação "Foi a falta dele..." era ambígua (o caso base existia, só não era alcançado) | "Os fantasmas nasceram de um caso base que nunca era alcançado." |
| Todos os capítulos | Faltava resumo no fim da fase | Novo cartão "O que você aprendeu" ao concluir cada capítulo |

Não encontrado: respostas erradas nos quizzes, V ou F, testes de mesa e testes automáticos (todas as soluções rodam e passam).

## 3. Decisões da Márcia (14/11) e o que foi feito

1. **input()** — Sim. Dia 2 ganhou parágrafo, fato, exemplo (input e leia) e o exercício novo "Pergunte ao cliente". O jogo responde às perguntas com valores de teste, ao rodar e ao testar.
2. **break e try/except** — Ensinar. Dia 5: parágrafo, fatos (com o erro comum do break fora do se), exemplo e exercício "O primeiro que serve". Madrugada: parágrafo, fatos (erro comum: except sozinho), exemplo e exercício "O pedido digitado errado".
3. **Revisão espaçada** — Sim. Cada quiz semanal da Parte 2 abre com 1 pergunta de capítulo antigo.
4. **Narração dos resumos** — Sim. Gravada em 15/11 junto com o resto da dublagem (161 falas).

Em aberto: leitura de arquivo segue só como exemplo na Semana 2 (no navegador não há arquivo do aluno).

## 4. Originalidade, fontes e licenças

**Conferência na web (14/11/2026):** buscas por frases do curso. Só a definição de algoritmo do Dia 1 era muito parecida com a de um site de cursos e foi reescrita. Frases como "O teste de mesa é sua lanterna" e "Quem domina dicionários entende JSON em minutos" não têm correspondência. Analogias (receita, caixa com nome) são de uso comum no ensino e foram escritas com palavras próprias. Enredo, personagens (Ayo, Nina, Kiara, Téo, Bit, Dona Cida, Jonas, Zuri), exercícios e código são originais. Observação: "Bit" também é o nome do mascote do app Coddy (formiga-robô); nosso Bit é outro personagem, com outro desenho. Risco baixo, mas registro.

**Fontes usadas só para conferir fatos:** documentação oficial do Python (docs.python.org: range, métodos de str, dict, sorted, int/float/str, input, break, try/except, operadores //, %), manual do VisuAlg (leia, interrompa, se/senão).

| Recurso | Licença | Uso comercial |
|---|---|---|
| Pyodide 0.26.2 | MPL-2.0 | Sim |
| qrcode-generator 1.4.4 | MIT | Sim |
| html2canvas 1.4.1 | MIT | Sim |
| jsPDF 2.5.1 | MIT | Sim |
| Fontes Fraunces, JetBrains Mono, Nunito Sans, Nunito, Baloo 2, Great Vibes | SIL OFL 1.1 | Sim |
| Sons e música | gerados no navegador (Web Audio) | Sim (próprios) |
| Cenários e retratos | SVG e canvas desenhados por código para o curso | Sim (próprios) |
| Vozes | Gemini TTS (termos do Google) + síntese do navegador | Conferir termos do Google para uso comercial |
| Logo Kora EduTech | da Márcia | Sim |

Dados: todos fictícios (clientes, pedidos, estoques, preços).

## 5. Revisão de 15/11 pelas regras atualizadas

| Regra | Situação encontrada | O que foi feito |
|---|---|---|
| Abertura em todos os cursos | Não existia | Primeiro em pixel art; depois, a pedido da Márcia, refeita com o motor de cenas do próprio jogo (mesmo design), passando sozinha desde 17/11. "Rever a abertura" na tela inicial e em Ajustes. Link de desafio pula a abertura. |
| Teclado: Espaço/Enter avançam, 1 a 3 escolhem opções | Só os diálogos usavam Espaço/Enter | Teclas 1–9 escolhem opções de quiz, V ou F e escolhas; Enter/Espaço acionam o botão principal da tela |
| Botão de tela cheia no computador | Não existia | Ícone no cabeçalho, opção em Ajustes e tecla F |
| Cada projeto guarda o próprio progresso | Não dava para trocar de projeto no meio; ao trocar, o progresso se perdia | Botão "Trocar de projeto" em cada etapa; o progresso de cada projeto fica salvo |
| Nenhum projeto usa o que não foi ensinado | O código final do Frete usava f-string com :.2f (não ensinado na Parte 1) e os 3 usavam if __name__ == "__main__" sem explicação | Frete passou a usar print com vírgulas; comentário explicando o bloco final nos 3 projetos |
| Ajustes | Texto das vozes dizia "vozes instaladas no aparelho" | Agora explica que as falas são gravadas |

Conferido sem problema: projetos não citam uns aos outros; prova rápida, cadeados, Voltar/Esc, combo, sequência de dias, modo relâmpago, desafio entre amigos, ranking via postMessage, certificado nos 4 níveis, nenhuma menção a faixa etária.

## 6. Revisão completa de 17/11/2026

Feita depois da narração das aulas pela Nina, da regra da entrevista simulada, da abertura automática e dos contos narrados pelo Mestre Ayo. Pela primeira vez com o verificador automático do curso, `qa/checar.py`, adaptado do Missão Commit, e com um teste geral nos 4 tamanhos, `qa/teste_geral.py`.

**Verificador (`qa/checar.py`).** Confere:
- respostas certas válidas e opções repetidas;
- prova rápida que repete o quiz do mesmo capítulo;
- prova, resumo e aula em todo capítulo;
- "simulada" no título de toda entrevista;
- gravação órfã, ou listada sem arquivo;
- fala sem gravação;
- aula sem roteiro de narração;
- termo de Python numa solução antes de ter sido ensinado;
- erros de console.

Primeira execução: **14 erros**. Depois das correções: **0 erros, 0 avisos**.

| Onde | Problema | Correção |
|---|---|---|
| Provas rápidas dos caps 1, 2, 3, 4, 6, 7 e 12 | 11 perguntas repetiam, com a mesma resposta, o quiz do próprio capítulo (quem fazia a prova via a resposta de novo no quiz). | Trocadas por perguntas do mesmo conceito com outro caso (ex.: 23 % 4 no lugar de 17 % 5; pontos ≥ 50 no lugar do frete ≥ 100; preço 19.90 → real; matriz [[5, 6], [7, 8]]). Explicações reescritas. |
| Áudio | Gravação órfã da fala do prólogo que a Márcia mandou tirar ("Salvador, Bahia. Debaixo de um baobá…"). | Arquivo e chave removidos. |
| Console | 404 do ícone da aba (favicon) | Ícone embutido no HTML. |
| Aulas | As 13 aulas não tinham voz. | Roteiro falado de cada aula: Por quê, Como, cartões, O quê e No mundo real. Símbolos viram palavras e o código das abas não é lido. Gravado na voz da Nina (Kore, 26 partes juntadas em 13 áudios). Começa sozinho ao abrir a aula, com botão "Ouvir/Pausar a Nina", também no Caderno. Para ao clicar em Praticar. |
| Entrevista | Regra nova: a entrevista é sempre uma simulação. | Títulos "Entrevista simulada", aviso no início, parecer "Resultado da simulação, só para treino…" e "Aprovação na simulação". Fala da Zuri regravada. |

**Conferido sem problema:**
- **Exercícios e projetos:** os 42 exercícios e as 9 etapas de projeto passam, e todo código inicial falha. O loop infinito é interrompido e o Python volta a funcionar.
- **Áudio:** as 185 gravações conferem com as falas; nenhuma fala está sem gravação.
- **Narração das aulas:** transcrita e comparada ao roteiro. As diferenças são erros do reconhecimento de fala ("Portugal" no lugar de "Portugol"), não da voz.
- **Teste geral nos 4 tamanhos (1366×768, 390×844, 844×390, 740×360):**
  - abertura passando sozinha até o fim, com voz em todas as falas (Chromium e WebKit);
  - botão "Rever a abertura" visível;
  - cadastro e mapa com cadeados;
  - prova rápida com 5 acertos concluindo o capítulo e abrindo o seguinte;
  - progresso que volta depois de recarregar;
  - Esc voltando;
  - aula com a Nina, editor de código, entrevista simulada com aviso e tela final;
  - sem rolagem lateral e sem erros no console.

**Fatos conferidos (contos dos búzios):**
- Anansi/anansesem e Nyame: tradição akan, contada como conto.
- Tear de Jacquard por volta de 1804, com cartões perfurados.
- Babbage e a Máquina Analítica com cartões (anos 1830).
- Nota de Ada Lovelace, de 1843, sobre "tecer padrões algébricos".
- Griôs e a kora na África Ocidental.

**Originalidade (17/11):**
- **Contos:** buscas por frases dos contos e da definição de algoritmo. Os contos seguem o enredo tradicional (o mesmo das versões do African Storybook, com licença CC BY), com texto próprio, sem frases copiadas.
- **Definição de algoritmo:** sem correspondência na web.
- **Provas novas e roteiros das aulas:** escritos para o curso.

**Decisões da Márcia (17/11):**
1. A narração da Nina começa sozinha ao abrir a aula: mantida.
2. "Na simulação" nas falas de contratação da Zuri (caps 9 e 14): feito, com as falas regravadas nas versões masculina e feminina.
3. O projeto Vendas abre mais cedo, com uma "Base rápida" de dicionários: feito em 18/11 (seção 7).

## 7. Vendas na Parte 1 com Base rápida (18/11/2026)

| O quê | Como ficou |
|---|---|
| Quando abre | Os 3 projetos abrem no fim da Parte 1 e podem ser feitos agora ou depois da Parte 2. |
| Base rápida: textos e dicionários | Aparece antes da etapa 1 do Vendas, **só para quem ainda não concluiu os caps 10 e 11** e só na primeira vez. Tem um "Por quê" e cartões curtos: split, uma variável para cada item, dicionário (com a analogia da agenda), erro comum (KeyError) e achar o maior. O exemplo resolvido roda (contar por chave e achar a chave de maior valor). Termina com uma pergunta de conferência com explicação e com os botões "Voltar aos projetos" e "Começar o projeto". O botão "Base rápida", dentro do projeto, reabre para qualquer aluno. Narração da Nina: botão "Ouvir a Nina". |
| Falas que dependiam da ordem | O Téo (cap 9) apresenta os três projetos. No cap 14, as falas da Zuri e do Davi mudam conforme o que o aluno já fez: sem Vendas (convite ao projeto avançado), com Vendas e menos de 3 projetos (convite a completar) ou com os 3 (revisar antes de fechar). Nenhum texto supõe outro projeto. |
| Telas finais e certificado | O Vendas conta como projeto em qualquer parte: a tela final e o certificado listam todos os projetos concluídos. |
| Conflito de versão | Outra conversa publicou o final com vídeo na prévia às 10:31. As mudanças foram aplicadas sobre essa versão, sem perder o vídeo. |

**Testes (18/11):**
- Verificador: 0 erros.
- `qa/teste_base.py` nos 4 tamanhos:
  - os 3 projetos aparecem abertos;
  - a Base rápida aparece, responde pelo teclado e libera a etapa 1;
  - ela não aparece de novo para quem já viu, nem para quem fez a Parte 2;
  - as três versões das falas do cap 14 mudam conforme o que o aluno já fez.
- Teste geral nos 4 tamanhos: sem problemas.
- Os 42 exercícios e as 9 etapas de projeto passam.

**Gravação (18/11):** as 6 falas novas foram gravadas com as vozes de sempre (Téo, Zuri, 3 do Davi e a narração da Nina na Base rápida) e conferidas com reconhecimento de fala. As gravações antigas `davi_ad5b4f` e `teo_a5ff7c` foram apagadas. Verificador: 0 erros, 0 avisos.

## 8. Revisão final para o site (19/11/2026)

Base: a prévia de 19/11 (versão 1795084267-d7ac), que traz a correção do botão Som feita em outra conversa: Som e M desligam música, eco e vozes. Por cima dela entraram as mudanças abaixo.

| O quê | Como ficou |
|---|---|
| Python dentro do site | Vem do CDN oficial do Pyodide. A pasta local `pyodide/` é usada só no teste fora do site. |
| Outros cursos ("Sua próxima missão") | O jogo manda `{origem:'kora-edutech', jogo:'codigo-baoba', tipo:'abrir', caminho}` ao site, no mesmo padrão do Pulsar. Se o site não trocar a página em 0,7 s, abre o curso em outra aba. |
| Aviso de marcação | "Marque a @koraedutech quando postar!" (saiu "a gente reposta as conquistas", que era promessa). |
| Chamadas no imperativo | Comece a aventura, Comece o capítulo, Comece este curso, Compartilhe, Baixe a imagem, Copie o texto, Adicione ao LinkedIn, Faça a prova rápida, Jogue de novo, Veja o seu certificado etc. Botões de controle (Voltar, Continuar, Dica, Executar) ficaram como estavam. |
| Reduzir movimento | Opção nova nos Ajustes. Segue o aparelho por padrão; ligada, tira tremidas, partículas, confete e o vídeo do final. |

**Testes (19/11):**
- **Verificador:** 0 erros, 0 avisos.
- **Exercícios e projetos:** os 42 exercícios e as 9 etapas de projeto passam.
- **Teste geral nos 4 tamanhos:** abertura que passa sozinha, cadeados, prova rápida, progresso salvo, Esc, aula, editor, entrevista simulada e final.
- **Base rápida:** funciona nos 4 tamanhos.
- **Certificado:** 4 níveis no pior caso, com 49 px de folga no rodapé.
- **Simulação do site (quadro isolado):**
  - nome da conta;
  - Python carregado do CDN;
  - ranking (pontuação e conclusão);
  - certificado travado, ou explicando que falta o nome;
  - final com Som e M, Reduzir movimento, mensagem "abrir" e aba de reserva.
- **Abertura com voz nas 5 falas e aulas narradas:** Chromium e WebKit.
- **Arquivos:** os 189 áudios são idênticos aos que já estão no site desde 18/11.

**Arquivo final:** `codigo-baoba.html` (sha256 1a51570b…f1, prévia 1795110563-30c2). No site, basta trocar o arquivo do jogo; os áudios e vídeos já estão em `public/jogos/baoba/`.

**Pendências do site (não do jogo):**
1. O site ainda não trata a mensagem "abrir". A aba de reserva herda o isolamento do quadro do jogo, então nela o login pode não funcionar. Para resolver no Lovable: tratar `tipo:'abrir'` navegando na janela principal, ou acrescentar `allow-popups-to-escape-sandbox` ao sandbox do iframe. O mesmo vale para o Pulsar.
2. O site ainda não guarda nem exibe o ranking: as mensagens `pontuacao` e `concluido` chegam, mas não são usadas.
3. O botão "Emita por R$ 9,90" (certificado Portfólio completo) mostra preço dentro do jogo. A regra de preço diz "só no site", mas a do certificado define essa taxa. Decisão da Márcia.
