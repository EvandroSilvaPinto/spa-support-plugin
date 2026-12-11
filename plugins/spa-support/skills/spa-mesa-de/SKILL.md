---
name: spa-mesa-de
description: Abrir a mesa de trabalho de um usuário no SPA pelo campo The way, quando o usuário pedir para entrar como alguém ou acessar a mesa de uma pessoa.
---

**Regra obrigatória — conferir antes de executar:** antes de qualquer ação que altere dados no SPA (mover, salvar, criar, editar, excluir, enviar, rodar lote ou script de alteração), apresente ao usuário, na conversa, um resumo para conferência — itens afetados (IDs e números), valores atuais e novos, opções marcadas ou deixadas em branco — e só execute após a confirmação explícita dele. Consultas somente leitura não precisam de confirmação.

Rotina do robô: `spa-mesa-de`. Use o pedido do usuário como entrada.

`python "<raiz-do-plugin>/spa_robo.py" orientacao --rotina spa-mesa-de`

A raiz do plugin fica dois níveis acima desta pasta. O robô devolve os parâmetros, o procedimento e as referências da rotina.
