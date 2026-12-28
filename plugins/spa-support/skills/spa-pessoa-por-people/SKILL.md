---
name: spa-pessoa-por-people
description: Use para localizar pessoa do RH do SPA por People (ID da pessoa).
---

Na PGE-MT de produção, execute `node "<raiz>/tools/consultar-cadastro.mjs" pessoa --people "<ID>"`. A raiz fica dois níveis acima da pasta da skill. Responda a partir do JSON com nome, People, ID do usuário confirmado e link.

Em outro ambiente ou com a API indisponível, use o RH da sessão autorizada conforme [contexto e conferência](../../references/operacao.md). Confira o People exato e preserve a distinção entre os IDs. Em caso de dúvida técnica, veja [Consulta pela API](../../references/api-cadastros.md).
