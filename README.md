# Atualizador automático de planilhas

Ferramenta para atualizar planilhas Excel automaticamente no Windows. Ao abrir
`iniciar_atualizador.cmd`, o usuário informa o caminho da pasta e o nome do
arquivo a atualizar. O lançador executa `AtualizarPlanilhas.exe`; os usuários
não precisam instalar Python.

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
`AtualizarPlanilhas.exe` juntos e abra o `.cmd`. O programa solicitará:

1. O caminho da pasta onde está a planilha.
2. O nome do arquivo, com ou sem extensão.
3. Após cada tentativa, se deseja atualizar outra planilha, inclusive quando a
   tentativa anterior falhar.

Por exemplo:

```text
Caminho da pasta: Y:\USERS\BRUNO PASTA E\1 - Planilha Acompanhamento\2. TABELA G
Nome do arquivo: ACOMPANHAMENTO_PASTA_G_Novembro_2026.xlsm.xlsx
```

Se o nome for informado sem extensão, o programa procura automaticamente:

- `.xlsx`
- `.xlsm`
- `.xlsb`
- `.xls`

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
