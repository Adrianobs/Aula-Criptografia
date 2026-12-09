# Resultado da implementação e validação

O pacote entrega seis módulos em uma janela Tk. As trilhas contêm entradas, operações, estados e saídas da execução selecionada. AES-GCM e RSA-PSS exibem dados observáveis das operações executadas por `cryptography`.

## Verificações reproduzíveis

| Comando ou procedimento | Resultado |
| --- | --- |
| `bash -n instalar.sh executar.sh` e `python3 -m compileall -q main.py core ui tests assets` | Sintaxe dos scripts e compilação Python verificadas. Também foi analisada a sintaxe dos fontes com a gramática Python 3.10. |
| `unzip -t laboratorio_criptografia.zip` | Integridade do arquivo e CRC das entradas verificados. |
| `./instalar.sh --offline` a partir de extração nova | Ambiente virtual criado e dependências instaladas do wheelhouse. |
| `./executar.sh` a partir de outra pasta, apontando para o script extraído | Janela aberta com o título **Laboratório de Criptografia**. |
| `.venv/bin/python -m unittest discover -s tests -v` no projeto extraído | 17 testes passaram. 14 de núcleo e 3 de integração gráfica. |
| `/usr/bin/python3 -m unittest discover -s tests -v` no diretório de desenvolvimento, com dependências isoladas no `PYTHONPATH` | Os mesmos 17 testes passaram com Tk 8.6.16 e Python 3.13.5. |

A instalação limpa usou Debian 13.7 x86_64, CPython 3.12.16, Tcl/Tk 9.0.4, Pillow 12.3.0, cryptography 51.0.1, cffi 2.1.1 e pycparser 3.12. A validação de interoperabilidade usou OpenSSL CLI 3.5.10. Os testes gráficos rodaram sob X.Org 1.21.1.16 com driver de vídeo virtual dummy. A janela foi testada em 1366×768 e 1024×768, com fonte padrão e máxima. Foram exercitados os seis exemplos, botões de ação e navegação, seleção de etapas, tabela, edição, cópia e fluxos práticos com arquivos.

## Evidências por módulo

| Módulo | Conferência |
| --- | --- |
| César | `ENCONTRO → LUJVUAYV` com k=7. Retorno modular, todas as 26 chaves, preservação de acentos e pontuação, concordância entre roda, tabela e candidatos. |
| AES-128 | SENHA com onze bytes `0B` produz `4b4eb939ef20094072e99c60192e1878`. O vetor bruto do FIPS 197, Apêndice C.1, produz `69c4e0d86a7b0430d8cdb78070b4c55a`. Conferidos estados da aplicação inicial da chave e da primeira rodada, subchaves e estados da inversa. Outras 40 combinações de chave e bloco comparadas ao AES-ECB de `cryptography` para bloco isolado. Validação de PKCS#7 e ida e volta exercitadas. |
| AES-128-GCM | Unicode e mensagem vazia recuperados. Duas cifragens geraram nonces diferentes. O pacote original foi rejeitado com outra chave de 16 bytes. Alterações em tag, cifra e nonce também foram rejeitadas. |
| RSA | Para `3,11,3`, obtidos `n=33`, `φ=20`, `d=7` e `C=31` para `M=4`. Ida e volta para todos os 33 valores, incluindo mensagens não coprimas com n. Para `7,13,5`, obtidos `n=91`, `φ=72` e `d=29`. |
| SHA-256 | As saídas coincidiram com `hashlib.sha256` para vazio, abc, 123, 124, Unicode, 55/56/64 bytes e mensagens multibloco. O encadeamento da trilha reproduziu o digest. A grade de 123 e 124 registrou 140 bits diferentes, ou 54,6875%. |
| Assinatura | No RSA didático, `σ=16` e `h′=4`. Alterações no resumo recebido ou na assinatura foram rejeitadas. A CLI OpenSSL validou a assinatura RSA-PSS emitida pelo laboratório. O fluxo gráfico preservou a assinatura e rejeitou mensagem alterada ou outra chave pública. |
| LSB | O PNG foi extraído em memória e depois de salvar e reabrir. Conferidos texto Unicode, preservação do arquivo de origem, cabeçalho binário, capacidade, ordem RGB, CRC inválido e UTF-8 inválido. No exemplo local, foram alterados 65 pixels e 108 canais, com variação máxima de 1. Após gravar e reabrir o JPEG de qualidade 75, o identificador LSB1 do exemplo estava ausente. O veredito depende dos bytes da imagem reaberta. |

## Relação com os materiais da aula

- O slide 40 apresenta inserção no canal azul. O protocolo do laboratório segue a ordem R, G e B da SPEC 04, com cabeçalho LSB1 de 12 bytes.
- No slide 21, a seta para `e=3` representa uma escolha possível. O laboratório aceita expoentes que satisfazem o intervalo e o teste de mdc.
- No slide 34, `h=4` é ilustrativo. A interface RSA didática identifica o resumo como um inteiro de exemplo. Na visão prática, o resumo SHA-256 vem da mensagem digitada e a assinatura usa RSA-PSS.
- O slide 42 contém uma atividade de fixação diferente. A lista entregue segue os seis itens da SPEC 05. O plano localizado pelo título era sobre algoritmos de ordenação. A sequência de criptografia usou a apresentação anexada e as SPEC.
- Os documentos anexados foram preservados. A implementação confirma os exemplos AES, César, RSA e SHA-256 usados na apresentação.

## Limitações

- A validação gráfica ocorreu em display virtual Debian. A combinação física Linux Mint, ambiente de janelas e projetor permanece sem teste direto.
- Os wheels são específicos para CPython 3.10 e 3.12 em Linux x86_64. A instalação offline foi executada com CPython 3.12.16. A execução com CPython 3.10 permanece sem teste em ambiente real.
- Mensagens longas e imagens têm os limites do README. As tabelas e prévias sinalizam os pontos de truncamento da trilha. LSB preserva a mensagem legível e CRC32 testa corrupção acidental.

## Referências técnicas

- [NIST FIPS 197, AES e vetores intermediários do Apêndice C](https://nvlpubs.nist.gov/nistpubs/fips/nist.fips.197.pdf#page=40)
- [NIST FIPS 180-4, Secure Hash Standard](https://csrc.nist.gov/pubs/fips/180-4/upd1/final)
