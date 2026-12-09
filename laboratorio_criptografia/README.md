# Laboratório de Criptografia

Aplicação desktop em português para graduação. Use o menu lateral para alternar entre César, AES-128, RSA, SHA-256, assinatura digital e esteganografia LSB.

## Instalar e executar no Linux Mint

Extraia o ZIP e abra um terminal na pasta onde ele foi baixado. Se já tiver extraído pelo gerenciador de arquivos, abra o terminal dentro da pasta `laboratorio_criptografia` e execute apenas os dois scripts.

```bash
unzip laboratorio_criptografia.zip
cd laboratorio_criptografia
./instalar.sh
./executar.sh
```

Se o sistema indicar ausência de Tkinter ou do suporte a ambientes virtuais, instale os pacotes do Mint e repita a instalação.

```bash
sudo apt install python3-tk python3-venv
```

O laboratório requer Python 3.10 ou superior e uma sessão gráfica. O instalador cria `.venv` e tenta primeiro as dependências locais. O wheelhouse inclui CPython 3.10 e 3.12 para Linux x86_64 com glibc 2.34 ou superior, como nas famílias Mint 21 e 22. Use `./instalar.sh --offline` para impedir consultas ao índice de pacotes durante a instalação. Tkinter e venv precisam estar previamente disponíveis no Python escolhido. Outras combinações de Python e arquitetura podem exigir instalação conectada para obter wheels compatíveis. O instalador aceita `LAB_PYTHON=/caminho/para/python3 ./instalar.sh`. Depois da instalação, `./executar.sh` usa os pacotes locais e a aplicação funciona offline.

## Navegar e projetar

- **Exemplo** ou **F2** repõe as entradas do módulo ativo. Escolha a operação para calcular a trilha.
- **Anterior**, **Próxima**, o seletor de etapa e **Tabela** navegam pela mesma execução. A tabela permite abrir a etapa com duplo clique. O seletor adicional separa rodadas ou blocos quando há muitos passos.
- **Copiar resultado** inclui entradas efetivas, parâmetros e saídas para colar no relatório. Os campos de chave dos exemplos são fictícios. Ações explícitas de salvar imagem e copiar texto são as únicas exportações da interface.
- **A+** amplia a fonte. **F11** alterna tela cheia e **Esc** sai. Recolha as entradas para ampliar a área das matrizes sem perder a navegação.

## Roteiro de demonstração

Cada linha cabe em cerca de 1–2 minutos. Selecione as demonstrações que couberem na aula de 45 minutos.

| Módulo | Sequência |
| --- | --- |
| César | Cifre `ENCONTRO` com `k=7`. Selecione a linha de T e acompanhe T → A na roda. Abra Frequências e depois decifre o texto cifrado que o módulo preencheu. |
| AES-128 | Cifre `SENHA` na visão de bloco. Mostre PKCS#7 e o preenchimento `0B`, navegue até Rodada 1 e compare as matrizes. Abra Rodada 10 para ver a sequência final sem MixColumns. |
| RSA | Clique em **Cifrar e recuperar**. Mostre `n=33`, `φ=20` e `d=7`. Use as tabelas de Euclides e da cifragem de 4 para 31. |
| SHA-256 | Compare `123` com `124`. Mostre a grade de bits e selecione `A · bloco 1` para abrir expansão e compressão. |
| Assinatura digital | Assine o resumo numérico 4. Troque **Resumo recebido** para 5, preserve σ e clique em **Verificar**. A visão RSA-PSS permite repetir o contraste com texto e chaves RSA de 2048 bits. |
| Esteganografia LSB | Clique em **Inserir** com a imagem local. Compare os canais no mapa e selecione uma linha real da trilha. Salve o PNG em um novo arquivo e reabra com **Extrair arquivo**. |

## Para os alunos

Use a lista em `ATIVIDADES.md` e cole os resultados no relatório.

- **AES-GCM** · Selecione **AES-GCM**, cifre, copie o resultado e decifre com a chave original. Edite somente a chave para outro valor válido de 16 bytes e clique em **Decifrar** novamente. O pacote permanece em memória. Uma nova cifragem cria outro nonce e outro pacote. **Exemplo** e **Limpar** descartam o pacote.
- **SHA-256** · Edite as duas mensagens e use **Calcular e comparar**. Copie os dois resumos e a contagem de bits diferentes.
- **LSB** · Insira em um PNG e salve o resultado em um arquivo diferente da origem. **Extrair arquivo** lê o arquivo selecionado do disco. **Testar JPEG** grava um novo arquivo com qualidade 75, reabre, compara com o PNG modificado e relata o que ocorreu na extração.

## Limites e testes

| Entrada | Limite interativo |
| --- | --- |
| César | 512 bytes UTF-8, chave de 0 a 25, substituição em A–Z |
| AES-128, bloco isolado | 15 bytes UTF-8 de texto claro mais PKCS#7, chave de 16 bytes e bloco cifrado de 16 bytes |
| AES-128-GCM e RSA-PSS | 16.384 bytes UTF-8 de texto por operação |
| RSA elementar | Primos distintos entre 2 e 997, com mensagem ou cifra numérica em `0 ≤ valor < n` |
| SHA-256 | 1.024 bytes UTF-8 por mensagem |
| LSB | PNG de até 4 milhões de pixels, payload de até 8.192 bytes UTF-8 e sujeito à capacidade. A trilha tabular mostra todo o cabeçalho e os primeiros 32 bytes do payload. |

As implementações rastreáveis de AES, César e RSA elementar servem ao ensino. A demonstração de um bloco AES e o padding PKCS#7 não fornecem autenticação. Hash compara conteúdo a partir de uma referência confiável. A assinatura depende do vínculo entre identidade e chave pública. LSB oculta bytes e o CRC32 confere corrupção acidental. Chaves e mensagens ficam em memória durante a sessão.

```bash
.venv/bin/python -m unittest discover -s tests -v
```

Em sessão gráfica, o comando inclui a integração Tk. Em terminal sem display, os testes gráficos são marcados como ignorados. Com Xvfb disponível, use `xvfb-run -a .venv/bin/python -m unittest discover -s tests -v`. O teste de interoperabilidade RSA-PSS usa a CLI OpenSSL quando disponível. Consulte `RESULTADO.md` para as verificações da entrega.
