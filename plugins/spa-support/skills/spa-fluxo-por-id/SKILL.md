---
name: spa-fluxo-por-id
description: Use para localizar fluxo do SPA por ID numérico ou código FLU.
---

Na PGE-MT de produção, execute `node "<raiz>/tools/consultar-cadastro.mjs" fluxo --id "<ID>"` ou troque `--id` por `--codigo` para FLU. A raiz fica dois níveis acima da pasta da skill. Responda a partir do JSON com nome, ID, código, fonte e link.

Quando a API estiver indisponível na produção, use `spa_consultar` (`tipo: fluxo`, `por: id` ou `codigo`) na réplica autorizada. Em homologação ou sem fonte adequada, use a sessão autenticada do ambiente solicitado. Descarte dados fictícios. Veja [Consulta pela API](../../references/api-cadastros.md) em caso de falha.
