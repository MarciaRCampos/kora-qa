# language: pt
@navegador
Funcionalidade: Progresso salvo

  Cenário: O progresso volta depois de recarregar
    Dado que o curso foi aberto com o progresso completo
    Quando a página é recarregada
    Então o progresso continua completo
