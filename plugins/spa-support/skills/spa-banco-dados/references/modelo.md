# Modelo de dados para revisão de consultas

Conceitos adaptados do Manual de Consultas SQL do SPA; isto não é o esquema completo. Use catálogo ou metadados do schema correto e confirme cada campo no ambiente antes de adotá-lo. Relação usada pela aplicação não implica chave estrangeira declarada.

| Pergunta | Caminho inicial a conferir |
|---|---|
| Qual é o processo? | `procedures.id` é o ID interno. Número SPA e número judicial não são substitutos automáticos. |
| Qual foi a movimentação? | `progresses.procedure_id → procedures.id`. O `step_id` é o da movimentação; pode repetir e não prova o passo atual. |
| Quem é o responsável atual ou da distribuição? | `procedures.responsible_id` e `procedures.distributed_user_id` têm sentidos diferentes. Confirme o campo de responsável original separadamente. |
| Qual é o nome da pessoa vinculada? | `users.person_id → people.id`; ID de usuário não é People. Não agrupe homônimos pelo nome. |
| Há relação com acompanhamento judicial? | Verifique `judicial_processes.procedure_id` e sua cardinalidade antes do JOIN. |
| Há registro histórico da alteração? | Confirme tipo, ID e conteúdo em `versions`, quando disponível. Ausência de versão não prova ausência de alteração. |

- Para contar processos, use IDs distintos quando houver multiplicidade. Para contar movimentos, declare a unidade. Em filtros de existência, considere `EXISTS` para evitar multiplicação. Não transforme um LEFT JOIN em exclusão sem perceber: condições no WHERE podem remover os sem vínculo.
- Para a última ocorrência de um passo por processo, filtre o passo e ordene por data e ID como desempate dentro de cada processo. Uma ocorrência não implica ação pendente.
- Para atributos JSONB, verifique qual documento contém o atributo (cabeçalho ou dados do movimento), o caminho e o tipo com uma amostra mínima. `->>` devolve texto. Diferencie vazio, ausente e inválido; só use fallback com prioridade definida.
- Confirme tipo do timestamp e fuso antes dos limites; não subtraia horas por padrão. Use início inclusivo e fim exclusivo. Documente qual data mede o evento e valide as bordas.
