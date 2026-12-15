# Como contribuir

Obrigado por considerar contribuir com o Atualizador de Planilhas.

## Reportando problemas

Antes de abrir uma issue, verifique se o problema já foi informado. Inclua:

- versão do Windows e do Microsoft Excel;
- passos para reproduzir o problema;
- comportamento esperado e comportamento observado;
- mensagens de erro e arquivos de log, removendo dados sensíveis;
- extensão do arquivo Excel usado (`.xlsx`, `.xlsm`, `.xlsb` ou `.xls`);

Não inclua planilhas ou dados pessoais em issues públicas.

## Sugerindo melhorias

Abra uma issue descrevendo o caso de uso, o comportamento esperado e os
impactos para usuários existentes. Mudanças relevantes devem ser discutidas
antes da implementação.

## Enviando alterações

1. Faça um fork do projeto e crie uma branch a partir de `main`.
2. Faça alterações pequenas e focadas.
3. Teste o código no Windows com uma versão suportada do Microsoft Excel.
4. Explique o problema resolvido e como validar a alteração na descrição do
   pull request.
5. Não inclua arquivos gerados, dados reais de planilhas ou credenciais.

O código-fonte usa Python e depende de `pywin32`. Preserve o comportamento
existente e mantenha mensagens voltadas ao usuário em português.
