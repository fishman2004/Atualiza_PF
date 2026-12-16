# AtualizaPF 1.0.0 | Verificação funcional

Os testes usam planilhas sintéticas, perfis temporários e uma instalação local do Excel. A demonstração continua separada. A validação local não cobre o ambiente da empresa. Consulte o [roteiro de homologação em rede](../docs/HOMOLOGACAO.md).

## Testes da versão 1.0.0

- Foram executados 55 testes Python, três testes JavaScript e três percursos de interface. O novo painel de recuperação passou por testes de teclado e largura nas janelas de 775, 950 e 1204 pixels, com os cinco temas. A revisão local incluiu análise com axe na largura de 1204 pixels.
- A simulação de falha de escrita do SQLite antes de iniciar uma operação confirmou que a fila não a executa. A falha após o processamento deixa a rotina pendente de revisão. Os testes também cobriram banco ausente, cópia inválida, recusa de recuperação, reversão da troca de arquivos e cadastro de formato anterior.
- O ensaio adicional `python tests/load_catalog.py` executou 100 tarefas simuladas, com 99 dependências da mesma origem. A recuperação preservou as 100 rotinas, os vínculos e as 100 linhas de histórico sem repetir tarefas. Esse ensaio não mede a velocidade do Excel.
- No Excel instalado, os quatro formatos foram verificados após reabertura. Foram exercitados Power Query, tabela dinâmica, backup obrigatório do XLS, fonte ausente e alteração da fonte antes da gravação.
- O ensaio de atualização usou os arquivos dos ZIPs de 0.9.0 e 1.0.0 com o roteiro de instalação atual em pastas temporárias. A entrada do desinstalador foi criada, atualizada e removida no registro do Windows com identificador exclusivo. A preferência de abertura automática foi testada em uma chave simulada. A atualização foi recusada com o perfil ocupado e o retorno à versão anterior foi bloqueado.

- O executável extraído do ZIP foi aberto em 100%, 125% e 150%. Em uma quarta abertura, o teste confirmou a restauração pela janela nativa após danificar o banco temporário. Foram conferidos os quatro cadastros, três registros de histórico, vínculo, tema, fila vazia, agendas desligadas e preservação dos bytes do cadastro danificado.

Os resultados das versões anteriores abaixo são históricos.

## Testes da versão 0.9.0

- A validação completa voltou a executar os 45 testes Python, três testes JavaScript, três percursos de interface, as provas no Excel com arquivos sintéticos e o executável extraído do ZIP nas escalas 100%, 125% e 150%.
- O instalador de ensaio foi compilado com o mesmo roteiro, usando pastas temporárias para o programa, o perfil, o menu e a área de trabalho. Foram conferidos os destinos dos atalhos, a reinstalação e a remoção. Um arquivo de cadastro fictício e um documento adicional permaneceram intactos.
- O ensaio recusou uma pasta ocupada por arquivos de terceiros, a troca e a remoção com o perfil aberto e a instalação de versão anterior. Um ensaio adicional empacotou a edição portátil 0.8.0 com o novo assistente, instalou a 0.9.0 por cima e confirmou o bloqueio da volta para a 0.8.0. Os 27 arquivos da edição nova foram conferidos contra o ZIP.
- O instalador de distribuição foi aberto até a tela de confirmação e cancelado. Conferimos as telas em português e os hashes dos pacotes. Os testes de instalação e remoção em pasta temporária não registram o aplicativo no Windows e não alteram o início automático. A integração com a lista de aplicativos instalados e a remoção da entrada de inicialização continuam pendentes de homologação em uma conta de teste.

## Testes da versão 0.8.0

- 45 testes Python e três testes JavaScript. Os testes de automação usam relógio controlado e simulam indisponibilidade, pausa durante consulta, repetição, encerramento inesperado, reabertura de uma fila antiga, avisos de conclusão e seletores de arquivo.
- A transferência de rotinas foi testada com caminhos e configurações sintéticos. Foram conferidos o remapeamento de dependências, o descarte de duplicatas já cadastradas, a exigência de teste manual e a rejeição de ciclos, campos inesperados e confirmações desatualizadas.
- Três percursos no navegador em 775, 950 e 1204 pixels. A revisão local adicional em 930 pixels conferiu as telas de monitoramento, interrupção e importação nos cinco temas, com teclado, caminhos longos e análise automatizada com axe.
- No Excel instalado, o teste de monitoramento reabriu a planilha e conferiu os dois valores gravados. Uma fonte sem alteração dispensou a atualização. A planilha manteve os mesmos bytes quando a fonte mudou antes da abertura e quando mudou após a cópia de segurança.
- A comparação usa data de modificação e tamanho. Alterações que preservem ambos podem passar despercebidas. Os testes locais não medem a confiabilidade dos horários de modificação em servidores corporativos. A exibição efetiva das notificações depende das configurações do Windows.

- O executável extraído do ZIP abriu com bandeja ativa em 100%, 125% e 150%. Confirmamos a persistência da opção de avisos de conclusão entre aberturas, a tela de importação, as atualizações ordenadas por dependência, o backup de XLS e os indicadores do período.

## Testes da versão 0.5.0

- 34 testes Python, três testes JavaScript e três percursos de interface. O teste de histórico usou mais de 800 registros, com limites de dia, virada do ano, nomes iguais em pastas diferentes, novas tentativas e bloqueios.
- A aba Desempenho foi exercitada com os cinco temas nas larguras de 775, 950 e 1204 pixels. Foram conferidos seleção de dias, filtros, teclado, leitura dos diagnósticos e abertura do cadastro. A análise automatizada com axe rodou na largura de 1204 pixels.
- Os testes com arquivos sintéticos voltaram a conferir os quatro formatos no Excel, consultas com falha e recuperação, duas execuções agendadas, restauração e indisponibilidade da pasta de backup.
- O executável extraído do ZIP abriu com perfis de teste do WebView2 em escalas de 100%, 125% e 150%. Os indicadores exibiram as três tentativas concluídas no Excel e persistiram nas reaberturas. O teste selecionou o intervalo de 14 dias e conferiu o número de dias exibidos.
- As capturas do relatório usam um exemplo fictício. A consulta real lê o histórico do perfil local. O tempo médio considera todas as tentativas iniciadas, inclusive repetições e falhas. A tela não estima tempo economizado nem valida a atualização das fontes.

## Testes da versão 0.4.1

O comando `python validar.py --completo` executou 31 testes Python, um teste de horários em JavaScript, três percursos de interface, os testes de integração no Excel e a validação do ZIP extraído. O aplicativo foi aberto nas escalas de 100%, 125% e 150%. A distribuição passou pela conferência de conteúdo, licença, arquivo executável e SHA-256.

Cinco casos novos cobrem cópias interrompidas, dados divergentes, recuperação repetida sem sobrescrita e retenção com uma versão alterada. A interrupção da transferência foi simulada em arquivos de teste. O teste integrado de agenda foi ampliado e executado novamente. O Excel reabriu a cópia recuperada com o valor da primeira rodada. A planilha atual preservou os bytes da segunda rodada. Em outro caso, o destino de backup estava indisponível e a gravação foi recusada sem alterar o original.

Não foi testada uma queda real de conexão em servidor corporativo. A validação dos arquivos novos não comprova a integridade de cópias antigas sem registro.

## Testes da versão 0.4.0

- 26 testes em Python, um teste de horários em JavaScript e três percursos de interface em 775, 950 e 1204 pixels. Incluem confirmação de novo caminho, cancelamento de repetição sem solicitante, ordem de horários vencidos, troca de temas, uso do teclado e verificação local de acessibilidade com axe na largura de 1204 pixels.
- A falha de substituição do XLS foi reproduzida em arquivos descartáveis. No Windows, o código corrigido usa [ReplaceFileW](https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-replacefilew) e exige uma cópia do original. O teste com dois conteúdos diferentes verifica a direção da troca. Outro confirma que uma edição externa anterior à substituição impede a troca.
- O Excel reabriu os quatro formatos e confirmou o resultado da fórmula. Foram exercitados bloqueio, falha de consulta, validação incorreta, Power Query com tabela dinâmica e duas rodadas agendadas em dados sintéticos.
- O executável extraído do ZIP, em um perfil de teste, atualizou uma origem XLSB, um relatório XLSX e uma planilha XLS. O teste comparou os bytes do backup XLS ao original. O WebView2 abriu nas escalas de 100%, 125% e 150%, com a rede do navegador em modo offline.
- O seletor para troca de caminho foi simulado. A inspeção verifica tamanho e data de modificação da planilha, sem garantir integridade nem atualização das fontes externas.

## Histórico de validação

Os resultados abaixo são cumulativos. O teste antigo de XLS checava o retorno da execução, o que não garantia a permanência do original. A verificação da versão 0.4.0 reabre a planilha e confere seu conteúdo.

- Excel desktop 16.0 no Windows x64. Abertura, recálculo e gravação de arquivos .xlsx, .xlsm, .xlsb e .xls gerados para teste. O arquivo .xlsm sintético não continha código VBA.
- Uma consulta de texto com origem indisponível manteve o arquivo original byte a byte. Após a restauração da fonte, o arquivo reaberto exibiu o valor novo. A cópia de segurança correspondia ao original. Quando outro Excel manteve o arquivo aberto, o atualizador registrou a indisponibilidade.
- Uma consulta Power Query carregada em tabela, com tabela dinâmica na mesma pasta, teve a fonte removida. A carga vazia gerou revisão e o arquivo permaneceu intacto. Com a fonte restaurada, foram confirmados o valor atualizado após a reabertura e a presença da tabela dinâmica.
- Uma regra de texto que não correspondia à célula impediu a gravação.
- Duas execuções da mesma rotina com relógio de teste, às 08h e 08h30, leram dois valores distintos do arquivo de origem no Excel real. Após cada rodada, o teste reabriu a planilha e conferiu o conteúdo. Foram criados dois backups.
- Nove testes do controlador, incluindo pausa, reinício, recuperação, duplicatas, horário perdido, tentativas, exportação, remoção e tempo limite simulado.
- Teste da prévia dos horários e três verificações de interface em 775, 950 e 1204 pixels. Revisão local com Playwright, axe e inspeção de capturas. Os cinco temas são selecionáveis.
- O executável extraído do ZIP abriu em perfil temporário com integração à bandeja. O teste alterou configuração, executou uma atualização manual com consulta no Excel, verificou o backup e reabriu o programa nas escalas de renderização de 125% e 150%, após 100%. Cadastro, tema e histórico persistiram.

## Limites a considerar

A versão 0.4.0 ainda não foi homologada na rede da empresa, em máquina limpa ou com as consultas e credenciais da equipe. A inicialização com o Windows não foi ativada. A falha durante a gravação foi simulada no controlador. Não houve interrupção forçada de uma gravação real. Os testes nativos partiram de um cadastro sintético e não percorreram o seletor de arquivos manualmente. O executável não possui assinatura digital.

Uma consulta que retorna conteúdo antigo aparentemente válido pode exigir uma regra de data ou texto. A atualização de um modelo de dados, de conexões especiais ou de vínculos externos pode exigir revisão manual. Não há promessa de cobertura universal das fontes do Excel. Para uso com dados importantes, comece em cópias e confira o resultado no Excel antes de ativar a agenda.


## Testes adicionais da versão 0.3.0

Foram exercitados a migração de um cadastro anterior, a ordem das origens compartilhadas, a recusa de ciclos e remoções inválidas, o bloqueio dos dependentes, a continuidade da fila, a recuperação de uma origem ocupada, o cancelamento e a retenção com recuperação sem sobrescrita. No executável para Windows, o teste incluiu uma planilha de origem antes de outra com uma consulta real e backup.

Não há sincronização central entre computadores. Não foram ativadas tarefas de inicialização nem testadas todas as configurações possíveis de rede. Os testes de retenção e restauração usaram pastas temporárias.
