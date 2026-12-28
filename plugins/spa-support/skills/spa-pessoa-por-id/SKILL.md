---
name: spa-pessoa-por-id
description: Use para localizar pessoa do RH do SPA por ID do usuário vinculado.
---

Na PGE-MT de produção, execute `node "<raiz>/tools/consultar-cadastro.mjs" pessoa --usuario-id "<ID>"`. A raiz fica dois níveis acima da pasta da skill. Use apenas o ID informado. Responda pelo JSON com nome, People, ID do usuário e link.

Se a sessão não permitir confirmar o vínculo, informe isso. Em outro ambiente ou com a API indisponível, use o RH da sessão autorizada conforme [contexto e conferência](../../references/operacao.md). Veja a [referência da API](../../references/api-cadastros.md) em caso de falha.
