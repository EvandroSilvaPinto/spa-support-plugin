---
name: spa-mover-processos
description: Use para mudar o responsável ou o passo de procedures, individualmente ou em lote.
---

Na PGE-MT, use a API se a sessão dedicada corresponder ao ambiente e à conta da demanda. Monte o JSON temporário com `procedure_ids` em texto e `responsavel_id` e/ou `passo_id`. Inclua `definitivo` e `provisorio` apenas quando pedidos. Resolva identificadores com as skills de consulta.

Execute `node "<raiz>/tools/movimentar-processos.mjs" --previa "<pedido.json>"`. A raiz fica dois níveis acima da pasta da skill. Apresente uma única conferência pelo JSON compacto com ambiente, conta, IDs, origem → destino e opções. Aguarde **confirmação explícita do usuário a essa conferência**. Um pedido para preparar a lista ou uma autorização genérica deixa a operação na etapa de prévia.

Somente depois da confirmação execute `node "<raiz>/tools/movimentar-processos.mjs" --confirmado "<recibo da prévia>"`. Relate os IDs verificados e pendentes. Se a origem, o destino ou a sessão mudar, peça nova confirmação de uma nova prévia. Se o retorno for incerto, confira cada ID antes de repetir.

Quando a API não puder conferir a tela ou o lote, use **Mover processos** pela interface autorizada e siga [contexto e conferência](../../references/operacao.md). Confira a seleção em todas as páginas e confirme o passo pelo código se “Último Movimento” mostrar um rótulo diferente. Consulte [a referência da API](../../references/api-movimentacao.md) em caso de falha.

## Planejar a redistribuição

Conte IDs distintos por responsável após conferir o código do passo e a data em **Recebido**. Percorra todas as páginas e reconcilie os IDs se a paginação mudar. Para duas pessoas, proponha transferir metade inteira da diferença da maior carga para a menor. Diferenças de zero ou um já estão equilibradas. Siga as prioridades do pedido. Na ausência delas, comece pelo recebimento mais antigo e use o ID para desempatar. Confira a identidade do destino, inclusive homônimos. Para um pedido de lista ou preparo do lote, entregue a lista.

Quando o pedido incluir o alinhamento do responsável original, use [spa-responsavel-original](../spa-responsavel-original/SKILL.md) apenas para os IDs cuja transferência já foi verificada. Se a segunda etapa falhar, confira o responsável atual antes de retomar a etapa pendente. Informe IDs movidos, contagens e pendências.
