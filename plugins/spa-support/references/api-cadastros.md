# Consulta de fluxos, passos e pessoas pela API

O cliente `tools/consultar-cadastro.mjs` usa a API autenticada da PGE-MT e a mesma [configuração de sessão e token](api-processos.md) da consulta de processos. A raiz do plugin fica dois níveis acima da pasta da skill.

| Recurso | Filtros |
| --- | --- |
| `fluxo` | `--id`, `--codigo` para FLU ou `--nome` |
| `passo` | `--id`, `--codigo` para STP ou `--nome` com `--fluxo-id` |
| `pessoa` | `--people`, `--nome` ou `--usuario-id`, com `--nome` ou `--people` como pista opcional |

O JSON contém até seis fichas. Se houver `mais: true`, refine a consulta. Preserve os homônimos e trate um resultado vazio como ausência dentro do escopo consultado. `fluxo_necessario` pede o ID do fluxo em buscas por nome de passo. `usuario_nao_confirmado` indica que a pesquisa do RH não permitiu confirmar o vínculo com aquele ID. Se já tiver o nome ou People, informe-o junto ao ID do usuário. Peça uma pista ou use a interface autenticada quando não houver correspondência confirmada.

Em homologação, outra instalação, ou quando a demanda exigir conta ou mesa específica, siga [contexto e conferência](operacao.md). Se a API não estiver disponível, os fluxos e passos da produção podem ser consultados por `spa_consultar` na réplica autorizada. Para pessoas, use o RH da sessão autenticada e confira People e ID de usuário separadamente.
