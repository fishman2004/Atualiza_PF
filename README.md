<p align="center">
  <img src="docs/imagens/atualizapf.svg" width="72" alt="">
</p>

<h1 align="center">AtualizaPF</h1>

<p align="center"><strong>Suas planilhas do Excel atualizadas no horário certo.</strong><br>
Escolha os arquivos, configure os horários e acompanhe cada atualização pelo histórico.</p>

<p align="center">
  <img src="https://img.shields.io/badge/vers%C3%A3o-1.0.0-2f6f9f" alt="Versão 1.0.0">
  <img src="https://img.shields.io/badge/Windows-10%20%7C%2011%20x64-0078D4" alt="Windows 10 e 11 x64">
  <img src="https://img.shields.io/badge/Excel-desktop-217346" alt="Excel desktop">
  <a href="LICENSE"><img src="https://img.shields.io/badge/licen%C3%A7a-MIT-2e8b57" alt="Licença MIT"></a>
</p>

<p align="center">
  <strong><a href="downloads/AtualizaPF-v1.0.0-instalador-win-x64.exe?raw=true">Baixar instalador</a></strong> ·
  <a href="downloads/AtualizaPF-Demo-v0.1.0-win-x64.zip?raw=true">Experimentar a Demo</a> ·
  <a href="downloads/AtualizaPF-v1.0.0-win-x64.zip?raw=true">Baixar portátil</a><br>
  <sub>A Demo usa dados fictícios e funciona sem Excel.</sub>
</p>

<p align="center">
  <img src="docs/imagens/lista.png" width="820" alt="Planilhas, horários e situação de cada atualização no AtualizaPF">
</p>

## Como começar

Para instalar, use **Baixar instalador** acima. Se baixou o projeto em **Code → Download ZIP**, extraia a pasta inteira. Os quatro executáveis estão na primeira pasta, junto deste README.

| Abra | Para quê |
| --- | --- |
| **`Instalar.exe`** | Instalar ou atualizar o AtualizaPF na sua conta do Windows. |
| **`AtualizaPF.exe`** | Abrir o programa instalado. Na primeira vez, oferece a instalação. |
| **`Demo.exe`** | Ver uma rotina de 32 segundos com três planilhas fictícias. |
| **`Desinstalar.exe`** | Abrir o assistente de remoção. O cadastro, o histórico e as planilhas ficam no computador. |

Os quatro arquivos são lançadores. Mantenha a pasta `downloads` ao lado deles. Para baixar um único arquivo, use os links do topo. Veja o [passo a passo de instalação](docs/instalacao.md).

> [!WARNING]
> A edição funcional salva nos arquivos originais. Comece com uma cópia, marque **Criar backup** e confira o resultado no Excel antes de ativar a agenda. Se usou as versões 0.2.0 ou 0.3.0 com arquivos XLS, confira os originais e os backups. Essas versões podiam remover um XLS durante a gravação.

## Como funciona

1. Em **Planilhas**, adicione os arquivos XLSX, XLSM, XLSB ou XLS que deseja atualizar.
2. Em **Configurar rotina**, escolha os dias e horários. Se o relatório depende de outra planilha, indique qual precisa ser atualizada primeiro.
3. Faça uma atualização manual e confira o resultado. Ative a agenda e deixe o aplicativo aberto ou minimizado.
4. Consulte a **Fila**, o **Histórico** e o **Desempenho** para acompanhar cada execução.

<p align="center">
  <img src="docs/imagens/agenda.png" width="820" alt="Agendamentos por planilha no AtualizaPF">
</p>

A edição funcional requer Windows 10 ou 11 x64, Excel para desktop, WebView2 e .NET Framework 4.8. Use uma única estação por planilha compartilhada. Os executáveis não têm assinatura digital.

## Documentação

- [Instalar, atualizar e desinstalar](docs/instalacao.md)
- [Agendas, monitoramento, dependências e recuperação](docs/rotinas.md)
- [Teste em rede corporativa](docs/HOMOLOGACAO.md)
- [Verificações da versão](aplicativo/VALIDACAO.md) · [Somas SHA-256 dos pacotes](downloads/SHA256SUMS.txt)

## Para desenvolvedores

O código está separado em [aplicativo](aplicativo/), [demonstração](demonstracao/) e [lançadores do Windows](tools/lancador/). As instruções de compilação ficam no README de cada pasta. Consulte o [guia de contribuição](CONTRIBUTING.md).

## Projetos irmãos

[Pombo](https://github.com/fishman2004/pombo) · [Hub dos Analistas](https://github.com/fishman2004/hub-analistas)

## Autores e licença

Bruno ([@brunoanalista7](https://github.com/brunoanalista7)) criou o [Atualizador automático de planilhas](https://github.com/brunoanalista7/Atualizador_Excel). O código, o executável e as instruções da [versão original](original/) estão preservados juntos.

Kayo Ibiapino ([@fishman2004](https://github.com/fishman2004)) desenvolve o AtualizaPF neste fork.

[Licença MIT](LICENSE) · Avisos das dependências em [aplicativo](aplicativo/licenses/) e [demonstração](demonstracao/licenses/).
