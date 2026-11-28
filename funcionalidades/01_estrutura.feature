# language: pt
@leitura
Funcionalidade: Estrutura do curso
  Regras que valem para todo curso da Kora e que dá para conferir
  sem jogar: só abrindo o arquivo.

  Cenário: O jogo abre sem erro
    Dado que o curso foi aberto no navegador
    Então não há erro no console

  Cenário: O progresso tem chave versionada
    Dado que o curso foi aberto no navegador
    Então a chave do progresso segue o padrão "mg_<jogo>_v<número>"

  Cenário: Toda pergunta tem uma resposta certa
    Dado que o curso foi aberto no navegador
    Então toda pergunta tem pelo menos 2 alternativas
    E toda pergunta tem exatamente 1 alternativa certa

  Cenário: A logo vem embutida no arquivo
    Dado o código do curso
    Então a logo da Kora está embutida como data URI

  Cenário: Os links ficam no site da Kora
    Dado o código do curso
    Então nenhum link aponta para "github.io"
