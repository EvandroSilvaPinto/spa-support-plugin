---
name: spa-fluxos
description: "Use when working with SPA Coreplan workflow configuration through its web interface, including new or duplicated steps, actors, distribution, phases, attributes, transition rules, automations, comparison, and validation without database access."
---

**Regra obrigatória — conferir antes de executar:** antes de qualquer ação que altere dados no SPA (mover, salvar, criar, editar, excluir, enviar, rodar lote ou script de alteração), apresente ao usuário, na conversa, um resumo para conferência — itens afetados (IDs e números), valores atuais e novos, opções marcadas ou deixadas em branco — e só execute após a confirmação explícita dele. Consultas somente leitura não precisam de confirmação.

Rotina do robô: `spa-fluxos`. Use o pedido do usuário como entrada.

`python "<raiz-do-plugin>/spa_robo.py" orientacao --rotina spa-fluxos`

A raiz do plugin fica dois níveis acima desta pasta. O robô devolve os parâmetros, o procedimento e as referências da rotina.
