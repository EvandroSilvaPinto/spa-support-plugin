# SPA Support · 0.11.0 sem robô

Consultas e operações usam a sessão autorizada do navegador fornecido pelo host. Para configurar esse acesso, leia [Conectar pelo host](skills/spa-fluxos/references/conexao-clients.md). Antes de alterar, siga [contexto e conferência](references/operacao.md).

Utilitários [offline](references/artefatos.md) preparam lotes, relatórios HTML e pacotes Apps Script sem interagir com o SPA. O plugin não instala serviços, credenciais, navegador, hooks ou MCP. Se o cliente fornecer `spa_consultar` por um MCP configurado separadamente, as skills de passo e fluxo podem usar o escopo autorizado da réplica.
