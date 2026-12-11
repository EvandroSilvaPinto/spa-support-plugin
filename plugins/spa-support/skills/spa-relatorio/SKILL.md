---
name: spa-relatorio
description: Gerar ou atualizar relatórios do SPA Support em HTML interativo ou em pacote BI para o Google Apps Script. Aplicar quando outra skill fornecer os dados e respeitar formatos explícitos.
---

**Regra obrigatória — conferir antes de executar:** antes de qualquer ação que altere dados no SPA (mover, salvar, criar, editar, excluir, enviar, rodar lote ou script de alteração), apresente ao usuário, na conversa, um resumo para conferência — itens afetados (IDs e números), valores atuais e novos, opções marcadas ou deixadas em branco — e só execute após a confirmação explícita dele. Consultas somente leitura não precisam de confirmação.

Rotina do robô: `spa-relatorio`. Use o pedido do usuário como entrada. Para BI no Google Apps Script, use `output` com extensão `.zip`. Para abrir o visualizador localmente, use `.html`.

`python "<raiz-do-plugin>/spa_robo.py" orientacao --rotina spa-relatorio`

A raiz do plugin fica dois níveis acima desta pasta. O robô devolve os parâmetros, o procedimento e as referências da rotina.
