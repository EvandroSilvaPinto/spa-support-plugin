# Movimentação de processos pela API

Use a API local da PGE-MT em modo `--spa`, com a sessão autorizada e o [token do cliente](api-processos.md). A raiz do plugin fica dois níveis acima da pasta da skill.

Grave um JSON temporário com `procedure_ids` como lista de IDs internos em texto e ao menos um destino: `responsavel_id` como ID de usuário vinculado ou `passo_id` como ID interno do passo. `definitivo` e `provisorio` são booleanos opcionais. Resolva nomes, números judiciais e códigos STP com as skills de consulta antes de montar o pedido.

```sh
node "<raiz>/tools/movimentar-processos.mjs" --previa "<pedido.json>"
```

A prévia devolve apenas conta, procedimentos, origens, destinos, opções e um recibo local válido por dez minutos. Apresente a conferência e aguarde a confirmação explícita do usuário. Use o recibo daquela prévia somente após a confirmação:

```sh
node "<raiz>/tools/movimentar-processos.mjs" --confirmado "<recibo>"
```

Se o estado mudar, gere uma nova prévia e peça confirmação dessa conferência. Se o retorno tiver IDs pendentes, falha de comunicação ou `resultado_incerto`, confira o estado de cada ID antes de retomar. Para sessão diferente, tela indisponível ou seleção não conferida, use a interface autenticada e siga [contexto e conferência](operacao.md).
