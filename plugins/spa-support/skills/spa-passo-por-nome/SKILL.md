---
name: spa-passo-por-nome
description: Use para localizar passo do SPA por nome completo ou parcial.
---

Na PGE-MT de produção, execute `node "<raiz>/tools/consultar-cadastro.mjs" passo --nome "<NOME>"`. Acrescente `--fluxo-id` só para restringir a busca a um fluxo confirmado. A raiz fica dois níveis acima da pasta da skill. Aguarde o comando se a primeira busca precisar montar o índice.

Responda pelo JSON com nome, ID, código, fluxo, fonte e link. Liste homônimos, refine se houver `mais: true` e informe cobertura incompleta se houver `parcial: true`.

Se a API estiver indisponível na produção, use `spa_consultar` (`tipo: passo`, `por: nome`) na réplica autorizada. Em homologação, use a sessão autenticada do ambiente solicitado. Descarte dados fictícios. Veja [Consulta pela API](../../references/api-cadastros.md) em caso de falha.
