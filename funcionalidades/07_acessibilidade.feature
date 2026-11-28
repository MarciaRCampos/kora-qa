# language: pt
@navegador
Funcionalidade: Acessibilidade

  Esquema do Cenário: A tela <tela> não tem problema grave de acessibilidade
    Dado que o curso foi aberto com o progresso completo
    Quando o aluno abre a tela "<tela>"
    Então a verificação de acessibilidade não acha problema grave

    Exemplos:
      | tela        |
      | inicio      |
      | menu        |
      | capitulo:1  |
      | certificado |
