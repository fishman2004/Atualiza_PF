# AtualizaPF

**Suas planilhas do Excel atualizadas sozinhas.** Cadastre os arquivos uma vez, escolha os dias e horários e acompanhe tudo em uma janela no Windows.

Bruno ([@brunoanalista7](https://github.com/brunoanalista7)) criou o [Atualizador automático de planilhas](https://github.com/brunoanalista7/Atualizador_Excel). Kayo ([@fishman2004](https://github.com/fishman2004)) desenvolve o AtualizaPF neste fork. A [versão original](docs/README-versao-original.md) continua neste repositório, sem alterações no código.

![Lista de planilhas do AtualizaPF com a situação de cada arquivo](docs/img/lista.png)

> [!IMPORTANT]
> **Se você usa arquivos antigos do tipo XLS, atualize antes de continuar.** O AtualizaPF 0.2.0 e a edição de teste 0.3.0 podiam remover o arquivo durante a gravação. Confira os originais e os backups. A versão 1.0.0 corrige a substituição e exige uma cópia de segurança para XLS. A correção não recupera arquivos já perdidos.

## Baixar

| Edição | Para quê | Precisa do Excel? | Download |
| --- | --- | --- | --- |
| **AtualizaPF 1.0.0** | Uso real. Instala para sua conta e cria atalhos. | Sim | [Baixar instalador](downloads/AtualizaPF-v1.0.0-instalador-win-x64.exe?raw=true) |
| **Portátil 1.0.0** | Mesmo aplicativo funcional, para abrir de uma pasta. | Sim | [Baixar ZIP](downloads/AtualizaPF-v1.0.0-win-x64.zip?raw=true) |
| **Demo 0.1.0** | Teste rápido de 32 segundos com dados fictícios. | Não | [Baixar demo](downloads/AtualizaPF-Demo-v0.1.0-win-x64.zip?raw=true) |

Não é preciso instalar Python. As somas para conferir os arquivos estão em [SHA256SUMS.txt](downloads/SHA256SUMS.txt).

## Primeiro uso

Se já usa outra versão, pause as agendas, aguarde o fim da fila e escolha **Sair** antes da troca. O aplicativo reutiliza o cadastro do seu perfil do Windows. Se a opção de iniciar com o Windows estava ativa, desligue-a na versão anterior antes de mudar de pasta.

1. Execute o instalador e abra o AtualizaPF pelo menu Iniciar. Se preferir o portátil, extraia o ZIP em uma pasta permanente e abra `AtualizaPF.exe`.
2. Clique em **Adicionar planilhas** e escolha uma **cópia de teste**.
3. Abra a configuração da linha e marque **Criar backup**.
4. Clique em **Atualizar agora** e confira o resultado na **Fila**, no **Histórico** e no próprio Excel.
5. Se deu certo, cadastre as planilhas do dia a dia e ative a agenda.

> [!WARNING]
> O aplicativo salva nos arquivos originais. Comece com cópias. Para XLSX, XLSM e XLSB, o backup é opcional e vem desligado. Para XLS é obrigatório.

## Recuperação do cadastro na versão 1.0.0

Depois de ajustar suas rotinas, abra **Configurações → Recuperação do cadastro → Criar cópia agora**. A última cópia fica no perfil local do Windows e é atualizada também ao escolher **Sair**. Ela guarda rotinas, vínculos, preferências e histórico. Mantenha backups separados das planilhas.

Se o cadastro estiver ausente ou danificado, o AtualizaPF procura uma cópia válida e pede confirmação. Confira a data antes de aceitar. O aplicativo preserva o arquivo danificado, descarta a fila antiga e desliga as agendas. Faça uma atualização manual, confira o resultado no Excel, reative as rotinas desejadas e retome as agendas.

![Recuperação do cadastro em Configurações](docs/img/cadastro.png)

Se a gravação do cadastro falhar, a fila para. Antes de reabrir, confira a última gravação da planilha e as permissões do perfil. A exportação do histórico também preserva arquivos existentes e exige um nome novo.

## Instalação e atualização

O instalador em português usa a sua conta do Windows. O atalho do menu Iniciar é padrão e o da área de trabalho é opcional. O assistente não inicia o aplicativo nem ativa agendas. O portátil e o instalado compartilham o cadastro de cada usuário.

Para atualizar uma instalação, pause as agendas, aguarde a fila e escolha **Sair**. Execute o instalador da nova versão. O processo é manual e preserva as configurações. Uma versão mais antiga não pode substituir uma instalação mais nova.

Para remover a instalação, procure **AtualizaPF** nos aplicativos instalados do Windows. O desinstalador preserva o histórico e as rotinas em `%LOCALAPPDATA%\AtualizaPF`, além das planilhas e dos backups. O instalador usa [Inno Setup](https://jrsoftware.org/), de Jordan Russell e Martijn Laan.

![Assistente de instalação do AtualizaPF com atalho opcional](docs/img/instalador.png)

## Novidades da versão 0.8.0

### Atualizar quando a fonte mudar

Em **Configurar rotina**, escolha os horários e abra **Monitorar fonte**. Por exemplo, se Vendas.xlsx já consulta Pedidos.csv, escolha esse CSV. O aplicativo mantém as consultas do Excel como estão.

Na primeira rodada agendada com a fonte disponível, a planilha é atualizada. Nas seguintes, o Excel só abre se mudou o tamanho ou a data de modificação da fonte desde a última atualização monitorada bem-sucedida. As verificações acontecem nos horários escolhidos. Arquivos vazios, indisponíveis ou gravados há menos de cinco segundos aguardam o próximo horário. Clique no nome da planilha para consultar o resultado.

Se houver várias fontes independentes ou se o arquivo puder mudar sem alterar tamanho e data, prefira uma agenda comum. Atualizações manuais e chamadas por dependência continuam funcionando. Versões antigas ignoram o monitoramento.

![Configuração de uma fonte externa de exemplo](docs/img/monitoramento.png)

### Levar rotinas para outro computador

Em **Configurações**, exporte um JSON e guarde-o em local privado. Ele inclui caminhos, dependências e textos de validação. As planilhas, os backups e o histórico ficam no computador de origem. Importe somente arquivos confiáveis de até 4 MB e 500 rotinas.

Confira a prévia. O aplicativo preserva os cadastros com o mesmo caminho. As novas rotinas ficam desligadas e sem limpeza automática de backups. Confira os caminhos de rede, faça uma atualização manual e valide o resultado antes de ativar cada agenda.

![Prévia da importação de rotinas](docs/img/transferencia.png)

### Acompanhar a fila

Ative **Avisar ao concluir** em Configurações para receber avisos de sucesso na bandeja. Se o aplicativo fechar inesperadamente com tarefas na fila, na próxima abertura ele mostra os arquivos afetados. As respectivas agendas ficam desligadas até você conferir os arquivos, executar um teste manual bem-sucedido e reativá-las.

## Desempenho na versão 0.5.0

Veja quantas tentativas terminaram com sucesso, quanto tempo levaram e quais planilhas ficaram bloqueadas. A aba **Desempenho** consulta o histórico local dos últimos 7, 14 ou 30 dias, inclusive os registros que já saíram da lista dos 500 mais recentes.

Selecione uma barra para investigar o dia. Abra uma linha em **Diagnóstico por planilha** para ver o motivo da ocorrência, como agir e se houve recuperação. Escolha **Maior tempo médio** para localizar as rotinas mais demoradas.

![Exemplo da aba Desempenho com dados fictícios](docs/img/desempenho.png)

## Outras melhorias desde a 0.2.0

Desde a versão 0.4.1, o aplicativo verifica o conteúdo antes de disponibilizar uma cópia de segurança ou uma recuperação. Se a cópia for interrompida, um arquivo parcial não entra na lista. A retenção mantém a quantidade escolhida de backups válidos, sem contar os que foram modificados depois da criação.

- **Planilhas vinculadas.** Em Configurar, use **Atualizar antes desta planilha**. As origens serão salvas mesmo em modo manual. Se uma falhar definitivamente, os relatórios que dependem dela ficam bloqueados. A fila continua com os demais arquivos.
- **Arquivos movidos.** Clique em **Conferir arquivos** para identificar caminhos indisponíveis. Ao clicar no nome, use **Localizar planilha** para confirmar o novo local sem refazer o cadastro. As agendas relacionadas são desativadas. Teste manualmente antes de reativar.
- **Recuperação.** Clique no nome e em **Ver backups** para recuperar uma cópia separada. É possível limitar as versões guardadas. O padrão é manter todas.
- **Histórico.** Confira duração das tentativas, bloqueios e falhas recorrentes nos últimos 500 registros. A exportação CSV contém o histórico completo.

![Conferência de caminhos com dados de exemplo](docs/img/conferencia.png)

## O que ele faz

- Atualiza consultas, incluindo Power Query, e tabelas dinâmicas pelo Excel instalado.
- Agenda por intervalo ou horário fixo, com escolha dos dias da semana.
- Configura uma planilha ou várias de uma vez, organizadas em grupos.
- Roda em segundo plano, junto ao relógio, e pode iniciar com o Windows.
- Tenta de novo em 5 e 15 minutos quando o arquivo está em uso ou a rede falha.
- Confere uma célula de data ou texto antes de salvar, se você quiser.
- Não salva a planilha quando uma consulta falha ou volta vazia.
- Guarda o histórico e exporta em CSV.
- Oferece cinco temas: Sistema, Claro, Escuro, Grafite e Alto contraste.

![Agendamentos no AtualizaPF](docs/img/agenda.png)

## Requisitos

- Windows 10 ou 11 x64 com .NET Framework 4.8 e WebView2 Runtime
- Excel para desktop instalado e ativado (só para a edição funcional)
- Computador ligado, sem suspensão, com a sessão do Windows aberta e acesso às planilhas e fontes

## Limites desta versão

- A 1.0.0 foi testada com arquivos sintéticos. Para uso em rede corporativa, siga o [roteiro de homologação](docs/HOMOLOGACAO.md) com cópias de teste.
- O executável não tem assinatura digital, então o Windows pode mostrar um aviso ao abrir.
- Planilhas com vínculos externos de fórmula, compartilhamento legado, macros antigas do Excel 4 ou conexões do modelo de dados são recusadas e precisam de atualização manual.
- Use um único computador por planilha compartilhada. Não há coordenação entre máquinas.
- A conferência compara a data de modificação e o tamanho com a última gravação feita pela versão atual. Ela não detecta alterações dentro das fontes do Power Query.

Veja o [manual](aplicativo/LEIA-ME.txt) e os [testes realizados](aplicativo/VALIDACAO.md).

## O que há no repositório

| Caminho | Conteúdo |
| --- | --- |
| [`downloads/`](downloads/) | Pacotes prontos para Windows |
| [`aplicativo/`](aplicativo/) | Código do AtualizaPF funcional |
| [`demonstracao/`](demonstracao/) | Código da demo |
| `atualizar_planilhas.py`, `iniciar_atualizador.cmd`, `AtualizarPlanilhas.exe` | Versão original |

Para compilar, siga o README de cada pasta.

## Contribuindo

Consulte [CONTRIBUTING.md](CONTRIBUTING.md). Não envie planilhas reais, credenciais nem o histórico exportado, que contém caminhos completos dos arquivos.

## Licença

[MIT](LICENSE). Os avisos das dependências estão em `licenses/`, dentro de cada edição.
