# language: pt
@navegador
Funcionalidade: Enquadramento nos 4 tamanhos de tela

  Esquema do Cenário: Nenhuma tela tem rolagem lateral em <tamanho>
    Dado que o curso foi aberto com o progresso completo na tela <tamanho>
    Quando o aluno passa por todas as telas do curso
    Então nenhuma tela tem rolagem lateral
    E nenhum botão visível é menor que 32 px
    E não há erro no console

    Exemplos:
      | tamanho  |
      | 1366x768 |
      | 390x844  |
      | 844x390  |
      | 740x360  |
