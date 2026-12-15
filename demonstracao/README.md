# AtualizaPF Demo

**Uma rotina de planilhas em 32 segundos.** Experimente a agenda, a fila e o histórico com três arquivos fictícios no Windows.

O AtualizaPF foi pensado para quem abre as mesmas planilhas todos os dias, atualiza as consultas e precisa saber quais arquivos ficaram prontos.

![Tela inicial do AtualizaPF com exemplos de três planilhas](docs/img/boas-vindas.png)

## Como experimentar

A edição demonstrativa ensina a montar uma rotina, agendar um grupo e acompanhar uma atualização simulada. Os exemplos usam nomes e horários fictícios. Nenhuma planilha real entra na demonstração.

1. Baixe [`AtualizaPF-Demo-v0.1.0-win-x64.zip`](../downloads/AtualizaPF-Demo-v0.1.0-win-x64.zip) pelo botão **Download raw file**.
2. Extraia a pasta inteira e abra `AtualizaPF-Demo.exe`. A edição Windows x64 usa o WebView2 Runtime e o .NET Framework 4.8.
3. Escolha **Iniciar demonstração**, **Adicionar exemplos** e **Salvar grupo**. Clique em **Configurar agenda** e confirme o intervalo de 30 minutos.
4. Use **Simular agora**. O relógio da demonstração avança em segundos.
5. Observe o que acontece quando uma planilha está em uso. Abra o histórico para conferir a segunda tentativa.
6. Use **Reiniciar demonstração** para voltar ao início ou explore os temas no canto superior direito.

O botão **Code → Download ZIP** baixa o repositório inteiro. Para experimentar só o aplicativo pronto, use o pacote acima.

### O que a demonstração mostra

| Arquivo fictício | O que acontece |
| --- | --- |
| Vendas.xlsx | A atualização termina na primeira tentativa. |
| Estoque.xlsb | O arquivo está ocupado. A fila continua e o aplicativo tenta mais tarde. |
| Custos.xlsx | A atualização termina enquanto Estoque aguarda. |

No fim, você verá três arquivos concluídos, quatro tentativas e uma nova rodada prevista para as 08h30. É possível repetir o cenário sem esperar meia hora.

![Custos em andamento enquanto Estoque aguarda uma nova tentativa](docs/img/fila-escuro.png)

**Explorar por conta própria** abre o grupo pronto. Mude dias, intervalos e horários para ver a prévia. A reprodução de 32 segundos usa o cenário padrão. Se você editar as regras, selecione **Restaurar exemplo** antes de confirmar.

### Temas

Escolha **Sistema**, **Claro**, **Escuro**, **Grafite** ou **Alto contraste**. A troca de tema preserva o andamento da simulação.

### O que fica no computador

A demo inclui o interpretador necessário e usa apenas os [dados fictícios incluídos](demo/cenario.json). O tema fica em `%LOCALAPPDATA%\AtualizaPF-Demo\tema.txt`. A fila e o histórico ficam na memória. A demonstração não abre planilhas pessoais, não pede cadastro e não configura tarefas no Windows.

Consulte o [guia de uma página em PDF](docs/AtualizaPF-Guia-da-demo.pdf) ou o [roteiro completo da demonstração](demo/ROTEIRO.md) para conhecer cada etapa antes de baixar.

## Desenvolvimento local

Use Windows x64 com Node.js 24, Python 3.13 x64, Microsoft Edge e WebView2 Runtime. A instalação das ferramentas de desenvolvimento requer acesso aos respectivos repositórios.

```powershell
npm ci
npm run build
npm test
npm run e2e
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

O comando de compilação também gera uma versão local em `dist/index.html`. Para empacotar o aplicativo, feche a janela da demo e execute os seguintes comandos na pasta do projeto.

```powershell
.\.venv\Scripts\python.exe package_demo.py
.\.venv\Scripts\python.exe release.py
node tests/windows.mjs
```

O teste nativo abre três sessões do próprio aplicativo com perfil temporário. Para validar o arquivo extraído, passe o caminho do executável como argumento para `tests/windows.mjs`. O teste usa uma porta de diagnóstico local temporária, ausente na execução normal. Consulte as [notas de validação](docs/VALIDACAO.md), as [capturas](docs/CAPTURAS.md) e os [avisos de terceiros](licenses/).
