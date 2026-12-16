# AtualizaPF 1.0.0

Edição funcional para Windows x64. A janela em React usa uma ponte local para o controlador Python. Cada arquivo passa por uma instância isolada do Excel. O aplicativo não usa o simulador da edição pública.

Consulte as [instruções](LEIA-ME.txt) e as [verificações da versão](VALIDACAO.md). Use um perfil de teste e planilhas confiáveis. O aplicativo pode gravar em originais.

## Recuperação local

O módulo `recovery.py` valida o banco SQLite antes de abrir a fila. A cópia de recuperação usa a API de backup do SQLite e passa por verificação antes de substituir a anterior. O aplicativo mantém uma cópia por perfil em `rotinas.recuperacao.sqlite3`. O arquivo contém dados privados e deve ficar fora do repositório. Esta cópia usa o mesmo disco e não protege contra perda do equipamento.

O usuário precisa aceitar a restauração. O programa prepara o banco recuperado em um arquivo temporário com as agendas desligadas. Se existir um cadastro anterior, ele é renomeado para `rotinas-anterior-<identificador>.sqlite3`. Em caso de transação pendente, acesso bloqueado ou ausência de cópia válida, preserve a pasta inteira e investigue a falha antes de mover arquivos.

## Monitoramento e transferência

O módulo `monitor.py` verifica até quatro fontes em paralelo nos horários da agenda. A comparação por data e tamanho considera a última atualização monitorada bem-sucedida. A fila do Excel permanece sequencial. Uma verificação sem execução aparece nos detalhes da planilha e fica fora dos indicadores de desempenho.

O módulo `routines.py` lê e grava o formato `AtualizaPF/1`. A prévia valida estrutura, caminhos e dependências sem abrir as planilhas. A confirmação usa os registros examinados e recusa um cadastro alterado desde a prévia. O novo cadastro começa com as agendas desativadas e sem exclusão automática de backups.

## Compilação

Ambiente de referência com Windows, Excel desktop, .NET Framework 4.8, Edge e WebView2 Runtime, Node.js 24 e Python 3.13 x64. Instalar as dependências requer conexão.

    npm ci
    npm run build
    python -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    .\.venv\Scripts\python.exe package_app.py
    .\.venv\Scripts\python.exe release.py

O executável fica em `dist/AtualizaPF.exe` e a distribuição em `release/`. Para desenvolvimento com interface, executar `app.py` depois da compilação do frontend. A versão de desenvolvimento compartilha o perfil local do executável. O HTML isolado depende da ponte nativa.

## Instalador por usuário

Use o [Inno Setup 6.7.4](https://jrsoftware.org/isdl.php) para a validação completa. Se o compilador estiver fora das pastas padrão, defina a variável de ambiente `ISCC` com o caminho absoluto de `ISCC.exe`. O comando `python validar.py --completo` usa a mesma árvore extraída do ZIP para compilar o instalador em português. O ZIP portátil pode ser criado separadamente com `release.py`.

O instalador usa um identificador permanente e a pasta `%LOCALAPPDATA%\Programs\AtualizaPF`. Para atualizar, encerre o aplicativo e execute o instalador novo. A verificação compara a versão do executável e o registro de versão em disco. A remoção mantém o perfil em `%LOCALAPPDATA%\AtualizaPF`.

Os ensaios executam uma variante do instalador com pastas temporárias para programa, perfil e atalhos. O instalador registra um desinstalador temporário com identificador único no Windows. O teste confere a entrada e a remoção, usando uma chave de teste para simular o início automático. A configuração real de inicialização permanece intacta. Nunca use uma compilação de ensaio como distribuição.

## Testes

O relatório de desempenho lê o histórico em lotes com uma conexão SQLite somente para leitura. A data local de conclusão e a identidade do cadastro determinam os grupos. O módulo `performance.py` separa tentativas, repetições e bloqueios. Os filtros e indicadores estão em `src/performance.ts`. A tela recebe um aviso de novos registros pelo número de sequência e refaz a consulta quando necessário.

Com as dependências instaladas, execute a validação integrada em `aplicativo/`.

    .\.venv\Scripts\python.exe validar.py
    .\.venv\Scripts\python.exe validar.py --completo

A primeira opção roda testes locais e compila a interface. A segunda acrescenta as provas no Excel, compila o aplicativo e testa o ZIP em um perfil temporário antes de copiá-lo para `release/`. Os testes usam planilhas sintéticas. A rotina não publica arquivos. Os comandos individuais abaixo ajudam a investigar falhas.

    npm test
    npm run e2e
    .\.venv\Scripts\python.exe tests/test_service.py
    .\.venv\Scripts\python.exe tests/test_chains.py
    .\.venv\Scripts\python.exe tests/test_locations.py
    .\.venv\Scripts\python.exe tests/test_backup_integrity.py
    .\.venv\Scripts\python.exe tests/test_performance.py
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

## Repositório completo

O aplicativo está em `aplicativo/`. Para a Demo, siga [as instruções próprias](../demonstracao/README.md). Cada edição contém seus avisos em `licenses/` e gera pacotes em `release/`. Atualize [os hashes](../downloads/SHA256SUMS.txt) ao substituir os arquivos de distribuição.

Os vínculos são validados em `chains.py`. O módulo `backups.py` verifica as cópias. Em `excel.py`, a substituição do XLS antigo usa a função Unicode do Windows com cópia obrigatória e verifica os dois arquivos. O teste `tests/probe.py` reabre os quatro formatos e compara o backup do XLS com os bytes originais. Execute os testes em série com o Excel disponível.
