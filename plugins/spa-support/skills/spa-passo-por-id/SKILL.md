---
name: spa-passo-por-id
description: Use para localizar passo do SPA por ID numérico ou código STP.
---

Na PGE-MT de produção, execute `node "<raiz>/tools/consultar-cadastro.mjs" passo --id "<ID>"` ou troque `--id` por `--codigo` para STP. Acrescente `--fluxo-id` se estiver confirmado. A raiz fica dois níveis acima da pasta da skill. Responda a partir do JSON com nome, ID, código, fluxo, fonte e link.

Quando a API estiver indisponível na produção, use `spa_consultar` (`tipo: passo`, `por: id` ou `codigo`, com `fluxo_id` quando confirmado) na réplica autorizada. Em homologação ou sem fonte adequada, use a sessão autenticada do ambiente solicitado. Descarte dados fictícios. Veja [Consulta pela API](../../references/api-cadastros.md) em caso de falha.
