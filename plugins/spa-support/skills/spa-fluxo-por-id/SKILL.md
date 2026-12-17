---
name: spa-fluxo-por-id
description: Use para localizar fluxo do SPA por ID numérico ou código FLU.
---

Na PGE-MT de produção, use `spa_consultar` (`tipo: fluxo`) na réplica autorizada: `por: id` para ID ou `por: codigo` para FLU. Não use dados fictícios. Se `mais`, refine; falta de resultado vale só para o escopo consultado.

Em homologação ou sem fonte adequada, use a sessão autenticada do SPA no ambiente solicitado. Confira usuário e mesa se visíveis. Não misture ambientes.

Retorne nome, ID, código, fonte e link `/flows/{id}` da ficha confirmada. Só leitura.
