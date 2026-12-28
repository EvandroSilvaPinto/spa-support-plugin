---
name: spa-passo-por-nome
description: Use para localizar passo do SPA por nome completo ou parcial.
---

Na PGE-MT de produção, use o fluxo confirmado em `node "<raiz>/tools/consultar-cadastro.mjs" passo --nome "<NOME>" --fluxo-id "<ID>"`. A raiz fica dois níveis acima da pasta da skill. Responda a partir do JSON com nome, ID, código, fluxo, fonte e link. Liste homônimos e refine se houver `mais: true`.

Sem fluxo confirmado ou se a API estiver indisponível na produção, use `spa_consultar` (`tipo: passo`, `por: nome`, com `fluxo_id` quando confirmado) na réplica autorizada. Em homologação ou sem fonte adequada, use a sessão autenticada do ambiente solicitado. Descarte dados fictícios. Veja [Consulta pela API](../../references/api-cadastros.md) em caso de falha.
