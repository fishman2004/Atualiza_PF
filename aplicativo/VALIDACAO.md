# AtualizaPF 0.2.0 | Verificação funcional

Esta entrega é um piloto para uso controlado. A demonstração pública continua separada. Os testes usaram arquivos criados localmente para esta finalidade. Os dados da empresa ficaram fora dos testes.

## O que passou

- Excel desktop 16.0 no Windows x64. Abertura, recálculo e gravação de arquivos .xlsx, .xlsm, .xlsb e .xls gerados para teste. O arquivo .xlsm sintético não continha código VBA.
- Uma consulta de texto com origem indisponível manteve o arquivo original byte a byte. Após a restauração da fonte, o arquivo reaberto exibiu o valor novo. A cópia de segurança correspondia ao original. Quando outro Excel manteve o arquivo aberto, o atualizador registrou a indisponibilidade.
- Uma consulta Power Query carregada em tabela, com tabela dinâmica na mesma pasta, teve a fonte removida. A carga vazia gerou revisão e o arquivo permaneceu intacto. Com a fonte restaurada, foram confirmados o valor atualizado após a reabertura e a presença da tabela dinâmica.
- Uma regra de texto que não correspondia à célula impediu a gravação.
- Duas execuções da mesma rotina com relógio de teste, às 08h e 08h30, leram dois valores distintos do arquivo de origem no Excel real. Após cada rodada, o teste reabriu a planilha e conferiu o conteúdo. Foram criados dois backups.
- Nove testes do controlador, incluindo pausa, reinício, recuperação, duplicatas, horário perdido, tentativas, exportação, remoção e tempo limite simulado.
- Teste da prévia dos horários e três verificações de interface em 775, 950 e 1204 pixels. Revisão local com Playwright, axe e inspeção de capturas. Os cinco temas são selecionáveis.
- O executável extraído do ZIP abriu em perfil temporário com integração à bandeja. O teste alterou configuração, executou uma atualização manual com consulta no Excel, verificou o backup e reabriu o programa nas escalas de renderização de 125% e 150%, após 100%. Cadastro, tema e histórico persistiram.

## Limites a considerar

A versão 0.2.0 ainda não foi homologada na rede da empresa, em máquina limpa ou com as consultas e credenciais da equipe. A inicialização com o Windows não foi ativada. A falha durante a gravação foi simulada no controlador. Não houve interrupção forçada de uma gravação real. Os testes nativos partiram de um cadastro sintético e não percorreram o seletor de arquivos manualmente. O executável não possui assinatura digital.

Uma consulta que retorna conteúdo antigo aparentemente válido pode exigir uma regra de data ou texto. A atualização de um modelo de dados, de conexões especiais ou de vínculos externos pode exigir revisão manual. Não há promessa de cobertura universal das fontes do Excel. Para uso com dados importantes, comece em cópias e confira o resultado no Excel antes de ativar a agenda.

Funcionalidades de evolução como encadear arquivos dependentes, coordenar vários computadores, fazer retenção automática de backups e enviar avisos pelo Teams ou por e-mail não fazem parte deste piloto.
