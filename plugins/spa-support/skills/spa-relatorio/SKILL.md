---
name: spa-relatorio
description: Use para gerar ou atualizar um relatório interativo do SPA ou preparar pacote de BI para Apps Script.
---

Quando o pedido for coletar por IDs explícitos, peça à [API local](../../references/api-operacao.md) somente as colunas necessárias e grave um JSON novo. Passe o arquivo diretamente ao gerador de relatório, sem copiar as linhas para a conversa. Confira os totais e campos pendentes. Preserve a fonte autorizada aplicável a consultas por outros filtros.

Use somente dados já coletados de fonte autorizada. Preserve o filtro, a origem, a data da coleta e a contagem distinta. Diferencie caso, andamento e etapa; sinalize cobertura incompleta. Siga [artefatos](../../references/artefatos.md) para gerar HTML único com busca, ordenação, filtros, CSV e impressão, ou ZIP de BI quando solicitado.

**Atualizar** recarrega a coleta do mesmo arquivo e preserva os filtros, sem consultar o SPA. Confira dados, links, total e filtros antes de entregar. Para o ZIP, gere apenas os arquivos; publicar e compartilhar são ações separadas.

## Entrega

Entregue um arquivo HTML autônomo e um link, inclusive ao atualizar, salvo quando o pedido indicar outro formato. Uma consulta pontual ou lista de IDs pode ser entregue diretamente no formato solicitado. Identifique data de recebimento e data do andamento separadamente. Em consultas paginadas, compare a contagem da fonte aos IDs distintos coletados.

Em tabelas de processos, vincule o ID da procedure à ficha do ambiente consultado. Preserve identificadores como texto e ordene datas e quantidades por valor. Mostre a contagem visível e diferencie uma consulta vazia de filtros que ocultam resultados. Use seções expansíveis para assuntos descritivos. Antes de entregar, verifique busca, ordenação, filtros e links.
