# Atualizador automático de planilhas

Ferramenta para atualizar planilhas Excel automaticamente no Windows. Ao abrir
`iniciar_atualizador.cmd`, uma janela permite selecionar uma ou mais planilhas.
O lançador executa `AtualizarPlanilhas.exe`, portanto os usuários não precisam
instalar Python.

O programa atualiza duas vezes as consultas da planilha, atualiza as tabelas
dinâmicas, salva e fecha o arquivo.

## Requisitos

- Windows
- Microsoft Excel instalado
- Acesso à pasta de rede do projeto e à pasta da planilha
- Unidade de rede da planilha disponível no computador do usuário

O executável inclui o runtime do Python e suas dependências. O Excel continua
sendo necessário, pois é usado para abrir, atualizar e salvar a planilha.

## Uso

Na pasta compartilhada do projeto, mantenha `iniciar_atualizador.cmd` e
`AtualizarPlanilhas.exe` juntos e abra o arquivo `.cmd`:

1. Clique em **Adicionar planilhas...** e selecione um ou mais arquivos.
2. Para adicionar arquivos de outras pastas, repita o procedimento.
3. Remova arquivos selecionados ou limpe a lista, se necessário.
4. Clique em **Atualizar lista**.

O seletor aceita `.xlsx`, `.xlsm`, `.xlsb` e `.xls`. Use Ctrl ou Shift para
selecionar vários arquivos em uma mesma janela.

## Comportamento

- A planilha só é considerada atualizada após ser salva.
- Arquivos abertos como somente leitura não são modificados.
- Cada execução cria uma instância local do Excel, permitindo atualizações
  simultâneas em computadores diferentes.
- Se duas pessoas tentarem atualizar o mesmo arquivo ao mesmo tempo, o Excel
  pode abrí-lo como somente leitura; nesse caso, a execução não o salvará.
- As consultas são configuradas para aguardar a conclusão no modo síncrono.
- Arquivos `.xlsm` podem ser atualizados; as macros são mantidas, mas o
  atualizador não executa código VBA.

## Desenvolvimento

O código-fonte está em `atualizar_planilhas.py`. Para executá-lo diretamente:

```powershell
py -m pip install pywin32
py atualizar_planilhas.py
```

O executável distribuído é um artefato compilado para Windows. Alterações no
código-fonte devem ser testadas com o Excel instalado antes de gerar uma nova
versão.

## Contribuindo

Contribuições são bem-vindas. Consulte [CONTRIBUTING.md](../CONTRIBUTING.md) para
saber como reportar problemas, sugerir melhorias e enviar alterações.

## Licença

Este projeto é distribuído sob a licença [MIT](../LICENSE).
