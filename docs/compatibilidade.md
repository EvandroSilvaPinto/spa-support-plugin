# Compatibilidade da candidata

As 21 skills estão nos manifestos do Codex, Claude Code e Antigravity. As operações pela interface usam as permissões e o navegador fornecidos pelo host. As consultas de processos podem usar a [API local da PGE-MT](../plugins/spa-support/references/api-processos.md), que mantém sua própria sessão autenticada.

| Skills | Verificação realizada | Falta verificar |
|---|---|---|
| Buscas de fluxo e passo (4) | Consultas parametrizadas em PostgreSQL embutido, contrato MCP por stdio com dados fictícios, busca por nome de fluxo, identificação de passo pelo nome no fluxo e abertura por ID em homologação | Busca global de passo fora do fluxo e conexão MCP direta com fonte autorizada, se disponibilizada |
| RH (3) | Busca por nome e confirmação do ID da pessoa no RH. O vínculo People → usuário foi confirmado em um caso pela consulta autorizada | Validar a busca inversa pelo ID de usuário na interface, sem confundi-lo com o ID da pessoa |
| Fluxos | Edição de descrição de passo em homologação, releitura e restauração | Validar as demais configurações (atores, fases, atributos, regras e automações) |
| Mesa | Mesa própria aberta em homologação; ida e volta verificadas pelo seletor nativo em produção, com a mesma conta e sem abrir processos | Disponibilidade do seletor depende do perfil |
| Entrar como | Página `/do_you_know_the_way`, seletor The way e botão Gimme the way observados em produção em uso anterior; roteiro conferido no pacote | Executar o roteiro da 0.13.0 ao vivo e verificar o retorno à conta original; o acesso à página depende do perfil |
| Mover processos | Ida e volta verificadas por ID, tanto individual como em lote, em homologação | Cenários adicionais de mudança de responsável e marcadores |
| Lote | Prévia e bloqueio de reenvio incerto com dados fictícios; ação em massa de ida e volta em homologação | Reconciliação ao vivo de resultado parcial e demais operações do lote |
| Responsável original | Em registro de teste com autorização específica, o formulário Ações executou a mudança e a restauração; consulta final confirmou o original vazio e o responsável atual preservado | Para lotes, ainda é preciso verificar o resultado de cada ID |
| Script | Salvar executou imediatamente as ações autorizadas. Em um registro de teste, Em andamento → Armazenado foi confirmado após recarga, com o responsável atual preservado | O teste não incluiu desarquivamento |
| Redundância de atributo | Origens e vínculo conferidos em homologação; o caso de teste tinha uma só origem, com ID confirmado no catálogo e no atributo associado. HTML conferido com dados fictícios | Cenário positivo com múltiplas origens equivalentes |
| Evidência | Roteiro e campos do documento conferidos; captura de tela feita em homologação | Fluxo completo até uma cópia de teste do documento, sem registrar chamado |
| Banco de dados | SQL-base executado sem recorte no Metabase; teste em PostgreSQL embutido confirma fluxo, limites de data e vazio | Métricas novas exigem validar regra de negócio e recorte |
| Dashboard | Coleção privada e pergunta BASE v01 conferidas no Metabase | Testar cada painel e vínculo de filtros com uma demanda definida |
| GLPI | Roteiro e limites de gravação verificados no pacote | Nenhum ticket real foi aberto ou atualizado nesta revisão |
| Relatório | Geração de HTML e ZIP Apps Script com dados fictícios, publicação privada por padrão | Importação do ZIP em Apps Script, se esse modo for habilitado |

Ler e gravar em homologação não autoriza escrita na réplica de produção. O MCP opcional usa stdio e Node 24, recusa uma fonte primária e não é instalado pelo plugin. O histórico e os testes do robô removido ficam disponíveis no Git na versão 0.10.1.
