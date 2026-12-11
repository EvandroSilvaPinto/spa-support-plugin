---
name: spa-levantamento-evidencia
description: Levantar evidências de um comportamento indevido do SPA (tela, contagem, ordenação, fluxo) e preencher o documento "Especificação de manutenção" para o dev, conferindo no Errbit quando o caso puder ter erro registrado em log. Usar quando o usuário pedir para abrir demanda, preencher a requisição ou o documento de manutenção para o dev, ou confirmar um defeito na tela.
---

**Regra obrigatória — conferir antes de executar:** antes de qualquer ação que altere dados no SPA (mover, salvar, criar, editar, excluir, enviar, rodar lote ou script de alteração), apresente ao usuário, na conversa, um resumo para conferência — itens afetados (IDs e números), valores atuais e novos, opções marcadas ou deixadas em branco — e só execute após a confirmação explícita dele. Consultas somente leitura não precisam de confirmação.

Rotina do robô: `spa-levantamento-evidencia`. Use o pedido do usuário como entrada.

`python "<raiz-do-plugin>/spa_robo.py" orientacao --rotina spa-levantamento-evidencia`

A raiz do plugin fica dois níveis acima desta pasta. O robô devolve os parâmetros, o procedimento e as referências da rotina.
