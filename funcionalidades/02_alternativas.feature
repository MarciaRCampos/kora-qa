# language: pt
@navegador
Funcionalidade: Alternativas sorteadas
  Quem clica sempre na primeira alternativa não pode passar no curso.
  A ordem de cada pergunta é sorteada na tela, onde quer que ela apareça.

  Cenário: A ordem das alternativas muda na entrevista
    Dado que o curso foi aberto com o progresso completo
    Quando o aluno abre a mesma pergunta 8 vezes
    Então a ordem das alternativas na tela muda pelo menos uma vez

  Cenário: A ordem das alternativas é sorteada no modo relâmpago
    Dado que o curso foi aberto com o progresso completo
    Quando o aluno abre o modo relâmpago 8 vezes
    Então a ordem das alternativas na tela não é sempre a original
