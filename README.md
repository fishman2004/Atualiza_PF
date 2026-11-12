# Atualizador automático de planilhas

Ferramenta para atualizar planilhas Excel automaticamente no Windows. Ao abrir
`iniciar_atualizador.cmd`, abre-se uma janela para selecionar as planilhas. O
lançador executa `AtualizarPlanilhas.exe`; os usuários não precisam instalar
Python.

O programa atualiza duas vezes as consultas da planilha informada, atualiza as
tabelas dinâmicas, salva e fecha o arquivo.

## Requisitos para usar

- Windows
- Microsoft Excel instalado
- Acesso à pasta de rede do projeto e à pasta da planilha
- A unidade de rede da planilha deve estar disponível no computador do usuário

O executável inclui o runtime do Python e suas dependências. O Excel continua
sendo necessário, pois é usado para abrir, atualizar e salvar a planilha.

## Executando

Na pasta compartilhada do projeto, mantenha `iniciar_atualizador.cmd` e
`AtualizarPlanilhas.exe` juntos e abra o `.cmd`:

1. Clique em **Adicionar planilhas...** e selecione um ou mais arquivos.
2. Para adicionar arquivos de outras pastas, clique novamente em **Adicionar
   planilhas...** e navegue até outra pasta.
3. Remova arquivos selecionados ou limpe a lista, se necessário.
4. Clique em **Atualizar lista**. As planilhas serão atualizadas em sequência e
   a janela mostrará o progresso de cada arquivo, incluindo **Atualizar Tudo
   1/2** e **2/2**, seguido de um resumo e eventuais falhas.

O seletor mostra estes formatos:

- `.xlsx`
- `.xlsm`
- `.xlsb`
- `.xls`

Em cada janela de seleção, use Ctrl ou Shift para escolher vários arquivos.

## Comportamento

- A planilha é considerada atualizada somente após ser salva.
- Arquivos abertos como somente leitura não são modificados.
- Cada execução cria uma instância local do Excel, permitindo que usuários em
  computadores diferentes executem o atualizador ao mesmo tempo.
- Se duas pessoas tentarem atualizar o mesmo arquivo simultaneamente, o Excel
  pode abri-lo como somente leitura; nesse caso, essa execução não o salvará.
- As consultas são configuradas para aguardar a conclusão no modo síncrono.
- Arquivos `.xlsm` podem ser atualizados; as macros são mantidas no arquivo,
  mas o atualizador não executa código VBA. A atualização é feita por meio das
  consultas/conexões e tabelas dinâmicas do Excel.
