# Homologação do AtualizaPF 1.0.0 em rede

A validação local usa dados fictícios. Este roteiro cobre o comportamento que depende de cada empresa, como permissões, bloqueios de arquivos, credenciais e tempo de resposta das consultas.

## Preparação

Use uma pasta de teste autorizada no compartilhamento, uma única estação e uma conta de teste com as mesmas permissões esperadas em operação. Separe cópias sem dados confidenciais. Confira se consultas e conexões apontam para fontes de teste. Pause as agendas e mantenha um backup independente.

Registre a versão do Excel e do Windows, o formato da planilha, o horário do teste, o resultado esperado e o obtido. Evite incluir nomes, caminhos internos ou credenciais em relatos públicos.

## Casos a conferir

| Caso | Como testar | Resultado esperado |
| --- | --- | --- |
| Atualização manual | Altere um valor conhecido na fonte, ative o backup, atualize e reabra a cópia no Excel. | O valor novo aparece na célula de controle e o backup contém o valor anterior. |
| Permissão insuficiente | Use uma pasta de teste sem permissão para gravação. | O arquivo permanece intacto e o histórico indica a falha. |
| Arquivo ocupado | Abra a cópia para edição em uma segunda sessão. Execute a rotina e libere o arquivo depois da primeira tentativa. | O aplicativo evita gravar sobre o arquivo bloqueado. Confira a tentativa seguinte e a planilha reaberta. |
| Fonte monitorada | Agende três verificações. Mantenha a fonte intacta na segunda e altere-a mais de cinco segundos antes da terceira. | A primeira e a terceira atualizam a planilha. A segunda dispensa o Excel. |
| Fonte indisponível | Renomeie apenas a fonte de teste, aguarde uma verificação e devolva o nome original. | Os detalhes indicam a indisponibilidade. A planilha permanece intacta. A rotina volta a conferir no horário seguinte. |
| Dependência com falha | Defina uma regra de validação que falhe na origem. | A planilha dependente fica bloqueada. A correção exige revisão antes da retomada. |
| Restauração de planilha | Recupere uma cópia em pasta separada e abra-a. | A versão recuperada tem o valor anterior. A planilha atual continua intacta. |
| Troca de versão | Com a fila vazia, crie a cópia do cadastro, pause as agendas, saia e rode o novo instalador. | Os cadastros, o histórico e os vínculos permanecem. A pausa continua ativa. |

## Critérios para liberar uma rotina

Exija duas rodadas consecutivas com dados conferidos no Excel e uma recuperação bem-sucedida de backup. Verifique se o tempo limite cobre a duração normal da consulta. Se uma gravação ficar incerta ou um valor divergir, mantenha a agenda desligada, preserve os arquivos envolvidos e investigue antes de repetir. Só uma estação deve atualizar cada planilha compartilhada.
