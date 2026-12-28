---
name: spa-fluxo-por-nome
description: Use para localizar fluxo do SPA por nome completo ou parcial.
---

Na PGE-MT de produção, execute `node "<raiz>/tools/consultar-cadastro.mjs" fluxo --nome "<NOME>"`. A raiz fica dois níveis acima da pasta da skill. Responda a partir do JSON com nome, ID, código, fonte e link. Liste homônimos e refine se houver `mais: true`.

Quando a API estiver indisponível na produção, use `spa_consultar` (`tipo: fluxo`, `por: nome`) na réplica autorizada. Em homologação ou sem fonte adequada, use a sessão autenticada do ambiente solicitado. Descarte dados fictícios. Veja [Consulta pela API](../../references/api-cadastros.md) em caso de falha.
