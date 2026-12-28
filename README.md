# SPA Support

O SPA Support 0.17.0 usa a [API local do SPA 0.5.2](api-spa/README.md) como primeira opção nas consultas compatíveis da PGE-MT. Processos, fluxos, passos e pessoas podem ser consultados pelo plugin assim que a API estiver em execução e o perfil dedicado do Chrome estiver autenticado.

## Começar a usar a API

Siga a [instalação e o primeiro acesso](api-spa/README.md#consultar-o-spa-da-pge-mt) para iniciar o servidor separado do plugin. O cliente usa `127.0.0.1:8787` e, no Windows, lê o token em `%LOCALAPPDATA%\ApiSpa\token.local` quando não há configuração explícita. Use `GET /health` para verificar o servidor e consulte uma ficha para conferir a sessão autenticada.

A 0.5.2 permite até duas leituras simultâneas e uma aba automatizada extra por vez. Buscas globais simultâneas compartilham a carga do índice e os relatórios por ID podem gravar a coleta direto em arquivo. As movimentações continuam exigindo confirmação explícita. Consultas ao Metabase e ao GLPI usam suas próprias fontes.

## Histórico de versões do plugin

**Versão 0.17.0** integra mais sete skills à [API local do SPA](plugins/spa-support/references/api-operacao.md). As consultas cobrem inventário de fluxos, Origens, contexto de procedures e seletores de mesa e usuário. Relatórios por IDs podem gravar a coleta diretamente em JSON. As consultas são compactas, e qualquer alteração no SPA continua sujeita à confirmação explícita antes de atuar na interface. Metabase e GLPI continuam nas fontes atuais.

**Versão 0.16.0** usa a API local para preparar e executar [movimentações conferidas](plugins/spa-support/references/api-movimentacao.md) no SPA da PGE-MT. A prévia e o resultado são JSON compacto. A execução exige confirmação explícita, revalida o lote e usa a sessão autorizada na tela nativa.

**Versão 0.15.2** permite que o cliente aguarde a busca global quando a ficha precisa ser localizada pelo código STP. O ID interno e o código STP são lidos separadamente.

**Versão 0.15.1** busca passos por nome em todos os fluxos visíveis à sessão e consulta pessoas pelo ID do usuário vinculado. As duas skills respondem a partir do JSON compacto. A primeira busca global de passo pode aguardar a preparação do catálogo em memória.

**Versão 0.15.0** integrou sete skills de fluxo, passo e pessoa à [API local da PGE-MT](plugins/spa-support/references/api-cadastros.md), com respostas em JSON limitadas aos campos necessários para cada consulta.

**Versão 0.14.1** reduz o contexto das consultas simples. A skill `spa-processo` executa o cliente diretamente e usa o JSON resumido para responder. A skill `spa-lote` reaproveita consultas repetidas na mesma demanda.

**Versão 0.14.0** adiciona consultas de processos por ID interno ou número judicial pela [API local da PGE-MT](plugins/spa-support/references/api-processos.md). As skills de lote, movimentação e evidências usam essa consulta para identificar a ficha quando necessário.

As 21 skills usam a sessão autorizada para operações pela interface. A API local e o [MCP de réplica](examples/replica-mcp/README.md) são integrações executadas separadamente.

## Catálogo de skills

- [`spa-banco-dados`](plugins/spa-support/skills/spa-banco-dados/SKILL.md) — Pesquisa na réplica pelo Metabase e preserva SQL, versões e diferenças.
- [`spa-chamado-glpi`](plugins/spa-support/skills/spa-chamado-glpi/SKILL.md) — Consulta, prepara e, com confirmação, registra ou atualiza chamados no GLPI, inclusive a partir do WhatsApp Web, e adiciona a solução.
- [`spa-dashboard`](plugins/spa-support/skills/spa-dashboard/SKILL.md) — Cria e revisa dashboards do SPA com perguntas SQL versionadas e validadas.
- [`spa-entrar-como`](plugins/spa-support/skills/spa-entrar-como/SKILL.md) — Entra no SPA com outro usuário pela página The way, após conferência.
- [`spa-fluxo-por-id`](plugins/spa-support/skills/spa-fluxo-por-id/SKILL.md) — Localiza um fluxo por ID ou código FLU.
- [`spa-fluxo-por-nome`](plugins/spa-support/skills/spa-fluxo-por-nome/SKILL.md) — Localiza um fluxo por nome completo ou parcial.
- [`spa-fluxos`](plugins/spa-support/skills/spa-fluxos/SKILL.md) — Analisa e ajusta passos, atores, regras, atributos e dependências de um fluxo.
- [`spa-levantamento-evidencia`](plugins/spa-support/skills/spa-levantamento-evidencia/SKILL.md) — Prepara evidências e o documento de manutenção. Não registra nem atualiza tickets no GLPI.
- [`spa-lote`](plugins/spa-support/skills/spa-lote/SKILL.md) — Prepara e confere tarefas repetidas; usa a ação em massa do SPA quando disponível.
- [`spa-mesa-de`](plugins/spa-support/skills/spa-mesa-de/SKILL.md) — Abre a mesa ou caixa de outra pessoa pelo seletor da conta conectada, sem trocar de usuário.
- [`spa-mover-processos`](plugins/spa-support/skills/spa-mover-processos/SKILL.md) — Move processos para outro passo e/ou responsável, após conferência.
- [`spa-passo-por-id`](plugins/spa-support/skills/spa-passo-por-id/SKILL.md) — Localiza um passo por ID ou código STP.
- [`spa-passo-por-nome`](plugins/spa-support/skills/spa-passo-por-nome/SKILL.md) — Localiza passos por nome completo ou parcial, com filtro opcional por fluxo.
- [`spa-pessoa-por-id`](plugins/spa-support/skills/spa-pessoa-por-id/SKILL.md) — Localiza a pessoa do RH pelo ID do usuário.
- [`spa-pessoa-por-nome`](plugins/spa-support/skills/spa-pessoa-por-nome/SKILL.md) — Localiza a pessoa do RH por nome completo ou parcial.
- [`spa-pessoa-por-people`](plugins/spa-support/skills/spa-pessoa-por-people/SKILL.md) — Localiza a pessoa do RH pelo ID da pessoa (People).
- [`spa-processo`](plugins/spa-support/skills/spa-processo/SKILL.md) — Localiza uma procedure por ID interno ou número judicial pela API local da PGE-MT.
- [`spa-redundancia-atributo`](plugins/spa-support/skills/spa-redundancia-atributo/SKILL.md) — Compara origens de atributos e propõe substituições equivalentes.
- [`spa-relatorio`](plugins/spa-support/skills/spa-relatorio/SKILL.md) — Gera relatório HTML interativo ou pacote de BI para Apps Script.
- [`spa-responsavel-original`](plugins/spa-support/skills/spa-responsavel-original/SKILL.md) — Confere e atualiza o responsável original com a rotina autorizada.
- [`spa-script`](plugins/spa-support/skills/spa-script/SKILL.md) — Revisa scripts fornecidos e orienta armazenamento pelo mecanismo autorizado do SPA.

Para achar fluxos e passos na réplica da PGE-MT, use um MCP configurado separadamente e com acesso autorizado; em homologação, use a sessão do ambiente correspondente. Para RH, use as permissões do SPA. A réplica não executa alterações e não substitui os fluxos de permissão do aplicativo.

## Uso e conferência

Em pesquisas de banco da PGE-MT, use a fonte PGEMT REPLICA pelo Metabase. Reuse uma coleção autorizada e separe uma subcoleção por estudo. Preserve a BASE v01, salve versões derivadas e anote o que mudou nos filtros, JOINs e resultados. Não grave na réplica.

No Codex: `$spa-support:spa-fluxos`. No Claude Code: `/spa-support:spa-fluxos`. O host precisa disponibilizar sua própria ferramenta de navegador/computador e o usuário precisa estar conectado ao SPA. Veja [conexão do host](plugins/spa-support/skills/spa-fluxos/references/conexao-clients.md). Nenhum cliente é configurado automaticamente.

No GitHub Copilot CLI, o catálogo deste repositório pode ser registrado como marketplace local. A skill `spa-processo` usa o mesmo [cliente e configuração da API](api-spa/README.md#usar-a-api-pelo-plugin).

### Entrar com um usuário ou abrir uma mesa

| Pedido | Skill | Caminho no SPA | Conta conectada |
|---|---|---|---|
| “Entre com o usuário João” | `spa-entrar-como` | `/do_you_know_the_way` → **The way** → **Gimme the way** | Passa a agir como João |
| “Abra a mesa de João” ou “acesse a caixa de João” | `spa-mesa-de` | `/workspace` → seletor **Minha mesa** | Continua a mesma |

As duas perguntam em caso de homônimos e esperam confirmação antes da troca. Se a mesa não estiver no seletor, a `spa-mesa-de` avisa e não troca de usuário por conta própria. O acesso a cada recurso depende das permissões da conta. O roteiro da `spa-entrar-como` ainda não foi executado ao vivo nesta versão.

### Conferência

Consultas são diretas. Para alterações, mostre ambiente, IDs, valores atuais → propostos e opções; espere confirmação explícita antes da ação. Confira o resultado antes de repetir. Lotes usam ação em massa nativa quando disponível ou execução assistida no host, não execução autônoma por um programa paralelo.

Os [utilitários locais](plugins/spa-support/references/artefatos.md) geram uma prévia de lote, HTML e ZIP para Apps Script sem acessar o SPA. Não publicam nada. O relatório “Atualizar” recarrega a coleta existente, preservando filtros. O modo de atualização só substitui arquivos gerados pelo modelo compatível e preserva o original quando a coleta é inválida.


### Redistribuição e relatórios

Para equilibrar a carga entre dois responsáveis, conte processos distintos por responsável e confirme que a coleta cobriu todas as páginas. Para relatórios, entregue HTML interativo também nas atualizações, salvo quando o pedido especificar outro formato.

## Validação

```sh
npm test
npm --prefix api-spa ci
npm --prefix api-spa test
cd examples/replica-mcp
npm ci --ignore-scripts
npm test
```

Em homologação, a edição reversível de passo e a movimentação de ida e volta individual e em lote foram verificadas. Também foram verificados a troca e o retorno de mesa, a alteração reversível de responsável original e o status Armazenado em um registro de teste. Salvar nas rotinas de script executou a ação imediatamente. A conferência de movimentação usa o ID da linha; “Último Movimento” pode mostrar o rótulo de retorno do passo. Para saber o que ainda não foi validado ao vivo, consulte [a matriz de validação](docs/compatibilidade.md).

Leia [a migração](docs/migracao-sem-robo.md) e [os limites do pacote](docs/compatibilidade.md). As rotinas que alteram o SPA só devem ser validadas em homologação com dados de teste e revisão explícita. Uma checagem do pacote não prova paridade das telas. Esta versão não desinstala versões anteriores. Para manter o pacote, atualize este README no mesmo commit de cada mudança.

Licença [MIT](LICENSE). Projeto independente.
