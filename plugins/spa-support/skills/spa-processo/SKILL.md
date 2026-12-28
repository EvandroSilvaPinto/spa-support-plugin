---
name: spa-processo
description: Use para localizar uma procedure do SPA por ID interno ou consultar um processo pelo número judicial, e retornar o link da ficha.
---

Preserve zeros e separadores. Use `--id` para procedure, ID interno ou link direto da ficha, e `--numero` para número judicial. Peça distinção só se o tipo for ambíguo.

Para uma consulta simples na PGE-MT, use o comando correspondente diretamente. A raiz é o diretório dois níveis acima da pasta deste `SKILL.md`.

```sh
node "<raiz>/tools/consultar-processo.mjs" --id "<ID>"
node "<raiz>/tools/consultar-processo.mjs" --numero "<NÚMERO>"
```

Com sucesso, informe o ID, o número judicial quando disponível e o link retornado. Encerre a consulta com esse JSON. Reaproveite o resultado se o mesmo identificador aparecer mais de uma vez na demanda.

Abra a [referência da API](../../references/api-processos.md) quando precisar configurar o cliente, interpretar uma falha ou saber quais campos estão disponíveis. Se a API estiver indisponível ou sem sessão, use a interface autorizada quando disponível. Para outro ambiente, conta, mesa ou campos que a API não oferece, siga [contexto e conferência](../../references/operacao.md). Preserve o significado de acesso negado, ausência de resultado e múltiplas fichas.
