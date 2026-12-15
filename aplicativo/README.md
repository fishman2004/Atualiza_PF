# AtualizaPF 0.2.0

Edição funcional para Windows x64. A janela em React usa uma ponte local para o controlador Python. Cada arquivo passa por uma instância isolada do Excel. O aplicativo não usa o simulador da edição pública.

Consulte as [instruções](LEIA-ME.txt) e as [verificações do piloto](VALIDACAO.md). Use um perfil de teste e planilhas confiáveis. O aplicativo pode gravar em originais.

## Compilação

Ambiente de referência com Windows, Excel desktop, .NET Framework 4.8, Edge e WebView2 Runtime, Node.js 24 e Python 3.13 x64. Instalar as dependências requer conexão.

    npm ci
    npm run build
    python -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    .\.venv\Scripts\python.exe package_app.py
    .\.venv\Scripts\python.exe release.py

O executável fica em `dist/AtualizaPF.exe` e a distribuição em `release/`. Para desenvolvimento com interface, executar `app.py` depois da compilação do frontend. A versão de desenvolvimento compartilha o perfil local do executável. O HTML isolado depende da ponte nativa.

## Testes

    npm test
    npm run e2e
    .\.venv\Scripts\python.exe tests/test_service.py
    .\.venv\Scripts\python.exe tests/probe.py
    .\.venv\Scripts\python.exe tests/query.py
    .\.venv\Scripts\python.exe tests/scheduled_excel.py
    node tests/windows.mjs dist/AtualizaPF.exe .venv/Scripts/python.exe

Os testes do Excel criam arquivos sintéticos locais. O teste de distribuição abre o executável em perfil temporário e inspeciona o WebView2 dessa execução em uma porta local temporária. A ausência dessa porta na inicialização comum é intencional. O teste de interface em navegador usa informações fictícias e cobre o visual. A prova de integração nativa usa a ponte real.

## Organização

- O arquivo app.py inicializa o banco local, a bandeja, a janela, os diálogos de arquivos e a ponte de comandos.
- O arquivo service.py controla a agenda, a fila, o histórico, as repetições e o estado no SQLite.
- O arquivo excel.py controla o processo filho, a atualização síncrona, as regras de validação, o limite de tempo e a gravação.
- A pasta src contém os componentes, a prévia dos horários, a arte vetorial e os temas.
- A pasta licenses contém os avisos das dependências redistribuídas.

O aplicativo precisa estar em execução na sessão do usuário. Não existe serviço remoto ou gerenciamento centralizado. O banco local não acompanha o pacote. Realize a validação em cópias representativas antes de ativar a gravação recorrente em pastas de produção.
