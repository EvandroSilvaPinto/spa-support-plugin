---
name: spa-pessoa-por-id
description: Use para localizar pessoa do RH do SPA por ID do usuário vinculado.
---

Na PGE-MT de produção, execute `node "<raiz>/tools/consultar-cadastro.mjs" pessoa --usuario-id "<ID>"`. Acrescente `--nome` ou `--people` se uma dessas pistas estiver disponível. A raiz fica dois níveis acima da pasta da skill. Responda a partir do JSON com nome, People, ID do usuário e link.

Se o vínculo não puder ser confirmado ou em outro ambiente, use o RH da sessão autorizada conforme [contexto e conferência](../../references/operacao.md). Confira o vínculo exato e preserve homônimos sem acessar documentos pessoais. Consulte a [referência da API](../../references/api-cadastros.md) para interpretar falhas.
