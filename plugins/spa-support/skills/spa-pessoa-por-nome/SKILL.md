---
name: spa-pessoa-por-nome
description: Use para localizar pessoa do RH do SPA por nome completo ou parcial.
---

Na PGE-MT de produção, execute `node "<raiz>/tools/consultar-cadastro.mjs" pessoa --nome "<NOME>"`. A raiz fica dois níveis acima da pasta da skill. Responda a partir do JSON com nome, People, ID do usuário confirmado e link. Liste homônimos e refine se houver `mais: true`.

Em outro ambiente ou com a API indisponível, use o RH da sessão autorizada conforme [contexto e conferência](../../references/operacao.md). Preserve a distinção entre os IDs e consulte apenas os campos necessários. Em caso de dúvida técnica, veja [Consulta pela API](../../references/api-cadastros.md).
