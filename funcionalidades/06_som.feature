# language: pt
@navegador
Funcionalidade: Vozes num player só
  No iPhone, cada fala num elemento de áudio novo sai muda.

  Cenário: Tocar várias falas usa um único elemento de áudio
    Dado que o curso foi aberto no navegador
    Quando o jogo toca 5 falas seguidas
    Então o jogo criou no máximo 1 elemento de áudio
