---
name: spa-processo
description: Use para localizar uma procedure do SPA por ID interno ou consultar um processo pelo número judicial, e retornar o link da ficha.
---

Use o identificador como texto. Para uma procedure, ID interno ou link direto da ficha, consulte por ID. Para um número judicial, consulte por número. Peça distinção se o tipo for ambíguo e preserve zeros e separadores.

Para a PGE-MT, use a API local conforme [Consulta pela API](../../references/api-processos.md). Informe o ID, o número judicial quando disponível e o link retornado. Em ambiente diferente, conta ou mesa específica, use a sessão correspondente do host conforme [contexto e conferência](../../references/operacao.md).

Se a API estiver indisponível ou a sessão estiver expirada, use a interface autenticada do ambiente solicitado quando estiver disponível. Preserve o significado de acesso negado, ausência de resultado e múltiplas fichas, e só confirme resultados observados.
