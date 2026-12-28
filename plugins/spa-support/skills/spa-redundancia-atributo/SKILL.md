---
name: spa-redundancia-atributo
description: Use para conferir atributos redundantes em Origens e propor variáveis de negócio equivalentes.
---

Comece pela [API local](../../references/api-operacao.md) com `inventario <fluxo> origens 1`. Use o ID da variável para consultar suas Origens e, quando houver um passo identificado, consulte `atributos` para confirmar tipo e vínculo. A lista inicial contém candidatos. Só o resultado com `referencias_confirmadas: true` confirma as Origens selecionadas. Use a interface para dados faltantes, ambiguidade e reconferência após eventual alteração aprovada.

Em Origens, compare cada referência e variável quanto a significado, tipo, escopo e efeito no fluxo. Nome parecido não prova equivalência. Liste fluxo e referência, estado atual, proposta, evidência e pendências. Para HTML, use [artefatos](../../references/artefatos.md) e o modelo de Referências por fluxo. A proposta não remove referências: se houver pedido de alteração, use [contexto e conferência](../../references/operacao.md) e revalide o resultado na interface autorizada.
