# SPA Support · 0.16.0

Use [spa-processo](skills/spa-processo/SKILL.md) para consultar uma procedure ou um número judicial pela [API local da PGE-MT](references/api-processos.md). As operações pela interface usam a sessão autorizada fornecida pelo host. Para configurar esse acesso, leia [Conectar pelo host](skills/spa-fluxos/references/conexao-clients.md). Antes de alterar, siga [contexto e conferência](references/operacao.md).

Nas consultas simples, a skill executa o cliente diretamente e usa apenas o JSON resumido. Consulte a referência para configurar o acesso ou investigar falhas.

As skills de fluxo, passo e pessoa usam o [cliente de cadastros](references/api-cadastros.md) para consultar a API local da PGE-MT.

A busca por nome de passo pode abranger todos os fluxos visíveis. A busca de pessoa por ID usa o identificador do usuário vinculado diretamente.

Utilitários [offline](references/artefatos.md) preparam lotes, relatórios HTML e pacotes Apps Script sem interagir com o SPA. O plugin não instala serviços, credenciais, navegador, hooks ou MCP. Se o cliente fornecer `spa_consultar` por um MCP configurado separadamente, as skills de passo e fluxo podem usar o escopo autorizado da réplica.

Para redistribuir um lote entre responsáveis, use [Mover processos](skills/spa-mover-processos/SKILL.md) com [prévia e confirmação pela API](references/api-movimentacao.md). Para relatórios, use [spa-relatorio](skills/spa-relatorio/SKILL.md). O padrão é HTML interativo, inclusive nas atualizações.
