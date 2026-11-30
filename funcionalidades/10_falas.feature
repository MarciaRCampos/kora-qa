# language: pt
@navegador
Funcionalidade: Cada fala toca uma vez
  No Missão Commit, a narradora repetia a fala inteira quando o aluno tocava em
  "Ver a resposta" (30/11/2026): o jogo redesenhava o quadro e mandava falar de novo.
  Botão que só revela algo na mesma tela não pode repetir a fala que já tocou.

  Cenário: Revelar uma resposta ou dica não repete a fala
    Dado que o curso foi aberto com o progresso completo
    Quando o aluno toca em cada botão de revelar do curso
    Então nenhuma fala toca de novo ao revelar
