# AtualizaPF Demo | Uma manhã em menos de um minuto

O objetivo é aprender a configurar uma rotina e entender como recuperar uma falha sem repetir todo o trabalho. Os horários abaixo pertencem a um relógio fictício.

## 1. Monte sua primeira rotina

Escolha **Iniciar demonstração**. Selecione **Adicionar exemplos** e marque Vendas, Estoque e Custos. Salve os três no grupo **Rotina da manhã**.

Defina o intervalo de **30 minutos**, de segunda a sexta, das **08h às 18h**. Confira as três primeiras execuções previstas, às 08h, 08h30 e 09h. A agenda existe apenas na simulação.

## 2. Acompanhe uma execução

Escolha **Simular agora**. O aviso **DEMO · Dados fictícios** acompanha toda a experiência. Pause ou avance para o próximo evento quando quiser.

| Hora simulada | Evento | O que observar |
| --- | --- | --- |
| 08h00 | Começa a atualização de Vendas. | A fila mostra a etapa em andamento. |
| 08h02 | Vendas termina. Estoque está em uso. | Estoque aguarda até 08h07 e Custos começa imediatamente. |
| 08h04 | Custos termina. | Duas planilhas estão prontas. Uma aguarda nova tentativa. |
| 08h07 | Estoque fica livre. | Apenas Estoque entra na fila novamente. |
| 08h09 | Estoque termina. | Três planilhas foram concluídas. A próxima rodada seria às 08h30. |

## 3. Entenda o resultado

Abra **Histórico** e filtre por Estoque. A primeira tentativa encontrou o arquivo ocupado. A segunda terminou normalmente. Nenhum arquivo real foi alterado.

Para testar outra aparência, alterne os temas durante uma execução. Para repetir a experiência, escolha **Reiniciar demonstração**. O histórico fictício é apagado e o tema escolhido permanece.
