# Consulta de fluxos, passos e pessoas pela API

O cliente `tools/consultar-cadastro.mjs` usa a API autenticada da PGE-MT e a mesma [configuração de sessão e token](api-processos.md) da consulta de processos. A raiz do plugin fica dois níveis acima da pasta da skill.

| Recurso | Filtros |
| --- | --- |
| `fluxo` | `--id`, `--codigo` para FLU ou `--nome` |
| `passo` | `--id`, `--codigo` para STP ou `--nome`, com `--fluxo-id` opcional |
| `pessoa` | `--people`, `--nome` ou `--usuario-id` |

O JSON contém até seis fichas. Se houver `mais: true`, refine a consulta. Preserve os homônimos. `parcial: true` indica que parte do catálogo de passos ficou indisponível ou que uma ficha mudou durante a validação. A primeira busca global pode aguardar a montagem do índice temporário, inclusive se o código STP precisar ser localizado no catálogo. Para pessoas, a API resolve o nome no seletor de usuários acessível à sessão e verifica o vínculo pelo ID no RH. `usuario_nao_confirmado` indica que a sessão não permitiu confirmar o vínculo.

Em homologação, outra instalação, ou quando a demanda exigir conta ou mesa específica, siga [contexto e conferência](operacao.md). Se a API não estiver disponível, os fluxos e passos da produção podem ser consultados por `spa_consultar` na réplica autorizada. Para pessoas, use o RH da sessão autenticada e confira People e ID de usuário separadamente.
