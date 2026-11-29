# language: pt
@conteudo
Funcionalidade: Dicionário do time (regra dos três nomes)
  Todo conceito técnico aparece com a metáfora (quando houver), o nome oficial,
  como na documentação, e o jeito que o time fala no mercado. Os três nomes vêm
  explicados antes de o aluno precisar deles.

  Contexto:
    Dado que o curso foi aberto no navegador
    E o dicionário do curso

  Cenário: Todo termo tem nome oficial, jeito do mercado e explicação
    Então todo termo tem nome oficial e explicação simples
    E todo termo traz pelo menos um jeito de falar do mercado

  Cenário: Nenhum jargão aparece antes de ser explicado
    Então nenhum nome de termo aparece nos textos antes do ponto onde ele é apresentado

  Cenário: O dicionário fica à mão do aluno
    Então o aluno consegue abrir o dicionário pelo jogo
