---
name: spa-passo-por-id
description: Use para localizar passo do SPA por ID numérico ou código STP.
---

Na PGE-MT de produção, use `spa_consultar` (`tipo: passo`) na réplica autorizada: `por: id` para ID ou `por: codigo` para STP. Use `fluxo_id` quando confirmado. Não use dados fictícios. Se `mais`, refine; falta de resultado vale só para o escopo consultado.

Em homologação ou sem fonte adequada, use a sessão autenticada do SPA no ambiente solicitado. Confira usuário e mesa se visíveis. Não misture ambientes.

Retorne nome, ID, código, fonte e link `/steps/{id}/edit` da ficha confirmada. Só leitura.
