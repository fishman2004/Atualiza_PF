# Instalação no Windows

## Qual arquivo baixar?

- **Quero instalar.** Baixe o [instalador completo](../downloads/AtualizaPF-v1.0.0-instalador-win-x64.exe?raw=true) e execute. Ele funciona sozinho.
- **Quero testar.** Baixe a [Demo](../downloads/AtualizaPF-Demo-v0.1.0-win-x64.zip?raw=true), extraia o ZIP e abra `AtualizaPF-Demo.exe`. A simulação usa dados fictícios e dispensa o Excel.
- **Prefiro a versão portátil.** Baixe o [ZIP portátil](../downloads/AtualizaPF-v1.0.0-win-x64.zip?raw=true), extraia para uma pasta permanente e abra o `AtualizaPF.exe` que está dentro dela.
- **Já baixei o repositório.** Se escolheu **Code → Download ZIP**, extraia tudo e use os quatro lançadores da pasta principal.

## Os arquivos da pasta

| Arquivo | O que acontece ao abrir |
| --- | --- |
| `Instalar.exe` | Confere a integridade do instalador em `downloads` e abre o assistente. |
| `AtualizaPF.exe` | Abre a instalação da sua conta ou pergunta se você quer instalar. |
| `Demo.exe` | Confere o pacote, executa a demonstração numa pasta temporária e remove o executável temporário quando ela fecha. |
| `Desinstalar.exe` | Abre o desinstalador gerado pelo assistente. Você confirma a remoção na janela do Windows. |

Os lançadores usam o .NET Framework 4.8. Mantenha a estrutura da pasta extraída. Se o Windows avisar sobre a falta de assinatura digital, confira a origem e os [códigos de verificação dos pacotes](../downloads/SHA256SUMS.txt). Em um computador gerenciado, siga as orientações da equipe de TI.

## Instalar ou atualizar

1. Use Windows 10 ou 11 x64 com WebView2 e Excel para desktop instalado e ativado. A versão pronta dispensa Python e Node.js.
2. Se já usa o programa, pause as agendas, aguarde a fila terminar e escolha **Sair**. Ao migrar da edição portátil, desative antes o início automático na edição antiga.
3. Abra `Instalar.exe` na pasta do projeto ou execute o instalador completo que baixou separadamente.
4. Escolha se deseja um atalho na área de trabalho e conclua. A instalação fica em `%LOCALAPPDATA%\Programs\AtualizaPF`.
5. Abra pelo menu Iniciar ou por `AtualizaPF.exe`. Antes de retomar suas agendas, siga o [roteiro de primeiro uso](rotinas.md#primeiro-uso).

![Assistente de instalação](imagens/instalador.png)

A atualização é manual. O instalador preserva o cadastro e recusa substituir uma versão mais nova por uma mais antiga. O instalador usa [Inno Setup](https://jrsoftware.org/), de Jordan Russell e Martijn Laan.

## Desinstalar

Feche o aplicativo com **Sair** e abra `Desinstalar.exe`. Também é possível remover o programa em **Configurações → Aplicativos → AtualizaPF** no Windows.

O cadastro e o histórico permanecem em `%LOCALAPPDATA%\AtualizaPF`. As planilhas e seus backups ficam onde estavam. A edição portátil e a instalada compartilham o perfil. A edição portátil não cria desinstalador.

## Versão original

O programa original do Bruno está preservado em [original](../original/). Para a versão atual, use os arquivos da pasta principal.
