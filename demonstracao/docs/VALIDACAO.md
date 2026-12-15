# Verificação da Demo 0.1.0

A demonstração reproduz um cenário em memória. Os resultados abaixo dizem respeito ao simulador e à edição para Windows. Nenhuma consulta do Excel é executada.

| Área | Resultado observado |
| --- | --- |
| D1 · Execução local | O executável extraído do ZIP abriu no Windows 10 x64. O processo recebeu um PATH reduzido aos diretórios do Windows e o WebView2 foi colocado offline durante o fluxo. O pacote inclui o interpretador e o HTML compilado. |
| D2 · Cenário | O teste contínuo no Edge percorreu os 32 segundos com três planilhas concluídas, quatro tentativas, zero pendências e próxima rodada teórica às 08h30. O filtro de Estoque manteve a falha e a recuperação. |
| D3 · Controles | Testes do relógio e da interface cobriram pausa, próximo evento, retomada, reinício e término sem execução adicional. |
| D4 · Aparência | Cinco temas verificados na interface. A versão Windows foi reaberta com o mesmo perfil temporário e manteve o tema escolhido. |
| D5 · Conteúdo | Conferência do inventário do ZIP, da ausência de módulos de automação do Excel e da igualdade entre o HTML empacotado e o HTML compilado. |
| D6 · Usabilidade | Jornada pelo teclado no Edge. Medições de sobreposição e transbordamento no DOM. Verificações automatizadas com axe e inspeção visual das capturas. Na versão Windows, a jornada com pausa e avanço passou em escalas de renderização de 100%, 125% e 150%. |

## Escopo e limites

A máquina de desenvolvimento possui Python e Excel. A verificação em um Windows limpo sem nenhum dos dois instalados permanece pendente. O teste de rede offline abrange a interface. Não houve captura de tráfego do sistema operacional. As escalas foram aplicadas ao WebView2, sem modificar as configurações do monitor do usuário. As verificações de acessibilidade cobrem os fluxos exercitados e não constituem certificação.

O executável não tem assinatura digital. Antes de distribuição pública, verificar em máquina limpa, conferir os direitos de distribuição e a integridade do arquivo, e atualizar a soma SHA-256 caso o pacote seja recompilado. O teste de distribuição usa um perfil temporário separado da preferência normal do aplicativo.
