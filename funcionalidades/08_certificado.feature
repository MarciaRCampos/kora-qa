# language: pt
@navegador
Funcionalidade: Certificado igual ao aprovado
  Qualquer diferença visual em relação à imagem aprovada é erro.
  Data, código e QR mudam de aluno para aluno e ficam fora da comparação.

  Esquema do Cenário: Certificados em <tamanho>
    Dado que o curso foi aberto com o progresso completo na tela <tamanho>
    Quando cada nível de certificado do curso é gerado
    Então nada sai da moldura nem encosta em outra parte
    E cada um é igual à imagem aprovada

    Exemplos:
      | tamanho  |
      | 1366x768 |
      | 390x844  |
      | 844x390  |
      | 740x360  |
