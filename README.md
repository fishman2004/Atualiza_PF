# AtualizaPF

**Suas planilhas do Excel atualizadas sozinhas.** Cadastre os arquivos uma vez, escolha os dias e horários e acompanhe tudo em uma janela no Windows.

O AtualizaPF é uma evolução do [Atualizador automático de planilhas](https://github.com/brunoanalista7/Atualizador_Excel), criado por Bruno. A [versão original](docs/README-versao-original.md) continua neste repositório, sem alterações no código.

![Lista de planilhas do AtualizaPF com a situação de cada arquivo](docs/img/lista.png)

## Baixar

| Edição | Para quê | Precisa do Excel? | Download |
| --- | --- | --- | --- |
| **AtualizaPF 0.2.0** | Uso real. Atualiza e salva as suas planilhas. | Sim | [Baixar aplicativo](downloads/AtualizaPF-v0.2.0-win-x64.zip?raw=true) |
| **Demo 0.1.0** | Teste rápido de 32 segundos com dados fictícios. | Não | [Baixar demo](downloads/AtualizaPF-Demo-v0.1.0-win-x64.zip?raw=true) |

Não é preciso instalar Python. As somas para conferir os arquivos estão em [SHA256SUMS.txt](downloads/SHA256SUMS.txt).

## Primeiro uso

1. Extraia o ZIP em uma pasta permanente e abra `AtualizaPF.exe`.
2. Clique em **Adicionar planilhas** e escolha uma **cópia de teste**.
3. Abra a configuração da linha e marque **Criar backup**.
4. Clique em **Atualizar agora** e confira o resultado na **Fila**, no **Histórico** e no próprio Excel.
5. Se deu certo, cadastre as planilhas do dia a dia e ative a agenda.

> [!WARNING]
> O aplicativo salva nos arquivos originais. Comece com cópias e deixe o backup ligado, pois ele vem desligado.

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

- Windows x64 com .NET Framework 4.8 e WebView2 Runtime
- Excel para desktop instalado e ativado (só para a edição funcional)
- Computador ligado, sem suspensão, com a sessão do Windows aberta e acesso às planilhas e fontes

## Limites desta versão

- A 0.2.0 é um piloto. Foi testada com arquivos sintéticos e ainda não passou por homologação em rede corporativa.
- O executável não tem assinatura digital, então o Windows pode mostrar um aviso ao abrir.
- Planilhas com vínculos externos de fórmula, compartilhamento legado, macros antigas do Excel 4 ou conexões do modelo de dados são recusadas e precisam de atualização manual.
- Use um único computador por planilha compartilhada. Não há coordenação entre máquinas.
- Os backups não são apagados automaticamente.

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
