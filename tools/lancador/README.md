# Lançadores do AtualizaPF

Os quatro executáveis da raiz seguem a organização do Pombo e do Hub dos Analistas. O código fica em `Lancador.cs`. O gerador compila com o compilador C# do .NET Framework do Windows, incorpora os ícones e inclui os nomes e os hashes dos pacotes. Os programas distribuídos em `downloads` não são recompilados.

## Como gerar novamente

1. Confira as versões em `aplicativo/package.json` e `demonstracao/package.json`. Copie os três pacotes validados para `downloads` e atualize `SHA256SUMS.txt`.
2. No Windows x64, instale as dependências do projeto com `npm ci --prefix aplicativo`. A renderização dos ícones usa o Edge e o Playwright do aplicativo.
3. Na raiz do repositório, execute `node tools/lancador/gerar.mjs`.
4. Extraia um ZIP da árvore completa em uma pasta de teste. Confirme a abertura do assistente, da Demo e da instalação de teste. Teste a remoção apenas em um perfil isolado.
5. Atualize os links de versão no README e em `docs/instalacao.md`. Envie os lançadores e os pacotes correspondentes na mesma revisão.

A marca em `docs/imagens/atualizapf.svg` reproduz o símbolo do aplicativo. Os símbolos de ação seguem a convenção dos outros projetos da conta. O gerador cria ícones de 16 a 256 pixels.

## Distribuição

Os links diretos do README apontam para os pacotes independentes. Os arquivos pequenos da raiz servem para quem extrai o repositório inteiro. A verificação do instalador e da Demo compara os pacotes com a versão usada na compilação. Ao trocar os pacotes, gere os lançadores de novo.
