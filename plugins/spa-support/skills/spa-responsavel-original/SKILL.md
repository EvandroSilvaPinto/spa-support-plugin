---
name: spa-responsavel-original
description: Use para conferir ou alterar o responsável original de uma ou mais procedures.
---

Use a [coleta da API local](../../references/api-operacao.md) para conferir, em lote, `responsavel_original` e os demais campos pedidos. Se vier `null`, localize um campo explícito na fonte autorizada antes de relatar ou propor alteração. Para identificar o destino, use [spa-pessoa-por-id](../spa-pessoa-por-id/SKILL.md) ou [spa-pessoa-por-people](../spa-pessoa-por-people/SKILL.md).

Não confunda responsável original com responsável atual. Confira People, ID do usuário vinculado e IDs internos das procedures, sem duplicatas. Use a operação oficial na sessão autorizada, se existir. Se a instalação exigir o modelo aprovado em Novo processo → Ações, siga [spa-script](../spa-script/SKILL.md) e [contexto e conferência](../../references/operacao.md); não invente scripts ou autorização. Antes de preencher, mostre IDs, antes → depois e conclusão. **Salvar nessa rotina pode executar imediatamente**: trate-o como execução e nunca salve de novo para “rodar”. Só avance após confirmação explícita e verifique o campo individualmente; histórico de ação não confirma todas as mudanças.
