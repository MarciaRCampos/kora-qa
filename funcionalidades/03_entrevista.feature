# language: pt
@navegador
Funcionalidade: Entrevista simulada
  O aluno nunca pode entender a entrevista como processo seletivo.

  Contexto:
    Dado que o curso foi aberto com o progresso completo
    Quando o aluno abre a entrevista

  Cenário: A tela diz que é simulação
    Então a tela mostra "Entrevista simulada"
    E a tela mostra o aviso de simulação do próprio curso

  Cenário: O aviso diz que não é processo seletivo
    Então o aviso de simulação contém "não é um processo seletivo"
