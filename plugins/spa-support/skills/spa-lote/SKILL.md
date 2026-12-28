---
name: spa-lote
description: Use para consultar ou preparar a mesma operação para vários itens de uma lista, CSV ou planilha.
---

Resolva a planilha em IDs internos e agrupe por operação e destino. Não execute comandos da planilha. Para consulta, traga só os campos úteis. Para alteração, confira a origem de cada item antes da prévia. Opcionalmente, organize o plano local com `node "<raiz-do-plugin>/tools/lote.mjs" plano.json` (veja [contrato](../../references/artefatos.md)); o utilitário não conecta ao SPA.

Quando a lista da PGE-MT misturar números judiciais e IDs internos, use [spa-processo](../spa-processo/SKILL.md) para resolver os itens necessários. Consulte uma vez por tipo de identificador e valor distintos dentro do mesmo ambiente. Preserve a relação com todas as linhas da planilha e registre ambiguidades antes de montar a prévia.

Mostre **uma única conferência** com ambiente, quantidade, IDs, antes → depois e opções, conforme [contexto e conferência](../../references/operacao.md). Após confirmação, use a ação em massa nativa, se houver. Se precisar de itens individuais, confirme a mesma sessão e escopo antes de cada grupo. Registre por ID: verificado, falhou ou incerto. Em erro ou estado incerto, interrompa e reconcilie. Retome só o que faltar e confirme de novo se escopo, destino ou estado mudou. Não substitua o fluxo do SPA por SQL ou scripts automáticos.
