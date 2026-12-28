---
name: spa-fluxos
description: Use para mapear, comparar ou alterar passos, atores, regras, atributos e demais configurações de um fluxo.
---

Para inventário, comece pela [API local](../../references/api-operacao.md). Consulte somente a seção solicitada, `passos`, `atores`, `variaveis` ou `atributos` de um passo, e siga `proxima` quando precisar da lista completa. Confira fases, regras, transições e demais detalhes na interface se a consulta compacta não os cobrir.

Confirme ambiente e fluxo conforme [contexto e conferência](../../references/operacao.md). Na leitura, use a sessão autenticada para validar contexto e dependências. A réplica autorizada ajuda a checar o catálogo, mas não é a fonte de alterações nem de homologação.

Para criar, duplicar ou editar, inventarie origem e destino; compare fases, atores executores/destinatários, atributos, regras, próximas etapas, modelos e automações. Consulte [operações](references/operacoes.md) e [regras e atores](references/regras-e-atores.md) conforme o pedido. Não presuma clonagem nativa completa nem equivalência pelo nome. Mostre IDs, antes → depois e opções; só altere pela interface depois da confirmação explícita. Após salvar, reabra e verifique regra e expressão separadamente. Não execute gatilhos em produção para provar configuração.
