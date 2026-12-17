---
name: spa-banco-dados
description: Use para estudar relações e JSON do SPA ou preparar, executar e versionar pesquisas SQL somente leitura no Metabase da PGE-MT.
---

Para dados reais da PGE-MT, use a sessão autorizada do Metabase e confirme **PGEMT REPLICA**. Execute somente SELECT ou CTEs de leitura; não escreva na réplica, no banco primário ou em homologação. Não use conexão direta ou exportação sem autorização. Salvar perguntas na coleção do Metabase não é gravar no banco consultado.

Antes de executar, defina unidade do resultado, recorte de fluxo e período; valide nomes, tipos, relacionamento e cardinalidade. Consulte [modelo de dados](references/modelo.md) só para as relações necessárias. Não confunda responsável atual, original, usuário da distribuição ou People. Uma movimentação histórica não prova o passo atual.

Para cada pesquisa real, siga [coleções e versões](references/metabase.md). Preserve o [SQL-base](references/base-processos.sql); não execute com parâmetros amplos por conveniência. Traga contagens e poucas colunas, não dados pessoais ou JSON bruto. Diferencie modelo preparado, execução e validação; indique lacunas e a data do dado.
