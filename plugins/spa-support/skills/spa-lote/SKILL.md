---
name: spa-lote
description: Use quando a mesma tarefa do SPA precisar ser repetida para vários itens — executar vários scripts, mover ou ajustar várias procedures com valores diferentes, consultar muitas pessoas, passos ou fluxos de uma lista ou planilha. O robô repete o trabalho a partir de um modelo e dos dados, com uma só conferência e um resumo curto.
---

**Regra obrigatória — conferir antes de executar:** antes de qualquer ação que altere dados no SPA (mover, salvar, criar, editar, excluir, enviar, rodar lote ou script de alteração), apresente ao usuário, na conversa, um resumo para conferência — itens afetados (IDs e números), valores atuais e novos, opções marcadas ou deixadas em branco — e só execute após a confirmação explícita dele. Consultas somente leitura não precisam de confirmação.

Rotina do robô: `spa-lote`. Use o pedido do usuário como entrada.

`python "<raiz-do-plugin>/spa_robo.py" orientacao --rotina spa-lote`

A raiz do plugin fica dois níveis acima desta pasta. O robô devolve os parâmetros, o procedimento e as referências da rotina.
