# SPA Support

**Versão 0.12.1**: a `spa-chamado-glpi` agora também parte de uma conversa no WhatsApp Web, pergunta os dados que não puder consultar e registra a solução, com conferência antes de cada gravação. As 19 skills agora não carregam código de automação de navegador do plugin, perfil gerenciado, cofre, atalho ou hook de instalação. Usam a sessão já autorizada pelo host. O [MCP de réplica](examples/replica-mcp/README.md) é opcional, somente leitura e não é instalado pelo marketplace.

## Catálogo de skills

- [`spa-banco-dados`](plugins/spa-support/skills/spa-banco-dados/SKILL.md) — Pesquisa na réplica pelo Metabase e preserva SQL, versões e diferenças.
- [`spa-chamado-glpi`](plugins/spa-support/skills/spa-chamado-glpi/SKILL.md) — Consulta, prepara e, com confirmação, registra ou atualiza chamados no GLPI, inclusive a partir do WhatsApp Web, e adiciona a solução.
- [`spa-dashboard`](plugins/spa-support/skills/spa-dashboard/SKILL.md) — Cria e revisa dashboards do SPA com perguntas SQL versionadas e validadas.
- [`spa-fluxo-por-id`](plugins/spa-support/skills/spa-fluxo-por-id/SKILL.md) — Localiza um fluxo por ID ou código FLU.
- [`spa-fluxo-por-nome`](plugins/spa-support/skills/spa-fluxo-por-nome/SKILL.md) — Localiza um fluxo por nome completo ou parcial.
- [`spa-fluxos`](plugins/spa-support/skills/spa-fluxos/SKILL.md) — Analisa e ajusta passos, atores, regras, atributos e dependências de um fluxo.
- [`spa-levantamento-evidencia`](plugins/spa-support/skills/spa-levantamento-evidencia/SKILL.md) — Prepara evidências e o documento de manutenção. Não registra nem atualiza tickets no GLPI.
- [`spa-lote`](plugins/spa-support/skills/spa-lote/SKILL.md) — Prepara e confere tarefas repetidas; usa a ação em massa do SPA quando disponível.
- [`spa-mesa-de`](plugins/spa-support/skills/spa-mesa-de/SKILL.md) — Identifica a mesa e acessa outra mesa quando autorizado.
- [`spa-mover-processos`](plugins/spa-support/skills/spa-mover-processos/SKILL.md) — Move processos para outro passo e/ou responsável, após conferência.
- [`spa-passo-por-id`](plugins/spa-support/skills/spa-passo-por-id/SKILL.md) — Localiza um passo por ID ou código STP.
- [`spa-passo-por-nome`](plugins/spa-support/skills/spa-passo-por-nome/SKILL.md) — Localiza passos por nome completo ou parcial, com filtro opcional por fluxo.
- [`spa-pessoa-por-id`](plugins/spa-support/skills/spa-pessoa-por-id/SKILL.md) — Localiza a pessoa do RH pelo ID do usuário.
- [`spa-pessoa-por-nome`](plugins/spa-support/skills/spa-pessoa-por-nome/SKILL.md) — Localiza a pessoa do RH por nome completo ou parcial.
- [`spa-pessoa-por-people`](plugins/spa-support/skills/spa-pessoa-por-people/SKILL.md) — Localiza a pessoa do RH pelo ID da pessoa (People).
- [`spa-redundancia-atributo`](plugins/spa-support/skills/spa-redundancia-atributo/SKILL.md) — Compara origens de atributos e propõe substituições equivalentes.
- [`spa-relatorio`](plugins/spa-support/skills/spa-relatorio/SKILL.md) — Gera relatório HTML interativo ou pacote de BI para Apps Script.
- [`spa-responsavel-original`](plugins/spa-support/skills/spa-responsavel-original/SKILL.md) — Confere e atualiza o responsável original com a rotina autorizada.
- [`spa-script`](plugins/spa-support/skills/spa-script/SKILL.md) — Revisa scripts fornecidos e orienta armazenamento pelo mecanismo autorizado do SPA.

Para achar fluxos e passos na réplica da PGE-MT, use um MCP configurado separadamente e com acesso autorizado; em homologação, use a sessão do ambiente correspondente. Para RH, use as permissões do SPA. A réplica não executa alterações e não substitui os fluxos de permissão do aplicativo.

## Uso e conferência

Em pesquisas de banco da PGE-MT, use a fonte PGEMT REPLICA pelo Metabase. Reuse uma coleção autorizada e separe uma subcoleção por estudo. Preserve a BASE v01, salve versões derivadas e anote o que mudou nos filtros, JOINs e resultados. Não grave na réplica.

No Codex: `$spa-support:spa-fluxos`. No Claude Code: `/spa-support:spa-fluxos`. O host precisa disponibilizar sua própria ferramenta de navegador/computador e o usuário precisa estar conectado ao SPA. Veja [conexão do host](plugins/spa-support/skills/spa-fluxos/references/conexao-clients.md). Nenhum cliente é configurado automaticamente.

Consultas são diretas. Para alterações, mostre ambiente, IDs, valores atuais → propostos e opções; espere confirmação explícita antes da ação. Confira o resultado antes de repetir. Lotes usam ação em massa nativa quando disponível ou execução assistida no host, não execução autônoma por um programa paralelo.

Os [utilitários locais](plugins/spa-support/references/artefatos.md) geram uma prévia de lote, HTML e ZIP para Apps Script sem acessar o SPA. Não publicam nada. O relatório “Atualizar” recarrega a coleta existente, preservando filtros. O modo de atualização só substitui arquivos gerados pelo modelo compatível e preserva o original quando a coleta é inválida.

## Validação

```sh
npm test
cd examples/replica-mcp
npm ci --ignore-scripts
npm test
```

Em homologação, a edição reversível de passo e a movimentação de ida e volta individual e em lote foram verificadas. Também foram verificados a troca e o retorno de mesa, a alteração reversível de responsável original e o status Armazenado em um registro de teste. Salvar nas rotinas de script executou a ação imediatamente. A conferência de movimentação usa o ID da linha; “Último Movimento” pode mostrar o rótulo de retorno do passo. Para saber o que ainda não foi validado ao vivo, consulte [a matriz de validação](docs/compatibilidade.md).

Leia [a migração](docs/migracao-sem-robo.md) e [os limites do pacote](docs/compatibilidade.md). As rotinas que alteram o SPA só devem ser validadas em homologação com dados de teste e revisão explícita. Uma checagem do pacote não prova paridade das telas. Esta versão não desinstala versões anteriores. Para manter o pacote, atualize este README no mesmo commit de cada mudança.

Licença [MIT](LICENSE). Projeto independente.
