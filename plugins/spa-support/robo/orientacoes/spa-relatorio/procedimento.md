Use o contexto que o robô devolver da aba do SPA no Edge para a consulta ou a conferência da alteração.

# Relatórios do SPA

Para um visualizador BI no Google Apps Script, informe `output` terminado em `.zip` e entregue o pacote gerado pelo robô. O pacote inclui o painel, o ponto de entrada e o manifesto do Apps Script. Informe o link da implantação se ela já existir e tiver sido atualizada. Em pedidos de HTML local, entregue o arquivo `.html` pronto para abrir no navegador. Preserve o formato existente ao atualizar um relatório anterior, salvo pedido em contrário. Uma consulta pontual ou um pedido de IDs separados por vírgula pode ser respondido diretamente no formato solicitado.

## Dados e cobertura

Use a consulta ou a skill do SPA adequada ao assunto. Preserve os filtros do pedido e informe no relatório a fonte, o momento de referência e a quantidade de registros. Para processos, diferencie passo atual de passo executado e data de recebimento de data de andamento. Se o usuário indicar uma consulta aberta, confira seus filtros e percorra todas as páginas. Compare o total exibido com os IDs distintos do conjunto coletado. Se houver divergência, reconcilie os dados ou identifique a cobertura parcial. Em atualizações baseadas em arquivo já coletado, indique a data dessa coleta.

## Entrega interativa

- Gere um HTML autônomo em português, com estilos e interações locais. Escape os valores vindos do SPA ao montar o HTML. Use somente os campos necessários ao pedido.
- Para tabelas, inclua busca, ordenação por coluna, contagem de resultados visíveis e filtros pelos campos relevantes, como responsável ou fluxo. Em relatórios descritivos, organize os assuntos em seções expansíveis com busca.
- No BI tabular, use a Visão executiva para os indicadores e gráficos, Carga por responsável quando o relatório incluir essa coluna e Registros para a tabela completa. Quando disponíveis, inclua Fluxo, Responsável, Tipo de prazo e Situação do prazo na coleta. O painel calcula os indicadores a partir dos registros coletados.
- Para processos, mostre o ID da procedure com link para a ficha no ambiente consultado. Preserve identificadores como texto e ordene datas e quantidades pelos seus valores.
- Em relatórios tabulares, permita exportar a seleção filtrada em CSV. Ofereça uma versão de impressão legível. Indique quando a consulta está vazia e quando os filtros locais ocultam todos os resultados.
- Use o visual padrão do BI e o botão Atualizar com persistência de filtros descritos abaixo.
- Antes da entrega, abra o arquivo, confira totais e links e teste busca, filtros e ordenação com os dados disponíveis. Teste também o botão Atualizar: aplique busca, filtros e ordenação, atualize e confirme que continuam aplicados. Ao atualizar, substitua também contagens, critérios e datas apresentados no HTML.

## Visual padrão do BI

Use o modelo do robô para todas as entregas visuais. O cabeçalho claro reúne título, dados da coleta, navegação e Atualizar. Os filtros ficam em um cartão e as métricas aparecem antes dos gráficos.

- Use cartões brancos com borda discreta em fundo claro e fontes do sistema. Mantenha o tema escuro, o layout de uma coluna em telas estreitas e a impressão em fundo branco.
- Use a mesma cor para cada situação no indicador e no gráfico: vermelho para vencidos, âmbar para vencimentos de hoje e roxo para os próximos sete dias.
- Na Visão executiva, priorize barras empilhadas por responsável ao lado da rosca de situações. Mostre as barras por fluxo e por tipo quando houver colunas correspondentes. As contagens descrevem a coleta entregue.

## Botão Atualizar sem perder filtros

No Google Apps Script, gere um novo pacote após a coleta, substitua o arquivo `BI` no projeto e atualize a implantação. O botão **Atualizar** recarrega a versão publicada. As instruções abaixo se aplicam à entrega local em HTML.

- Entregue **um único arquivo .html**: os dados ficam embutidos em `<script id="dados" type="application/json">` (fonte, órgão, ambiente, momento de referência e registros), lidos com `JSON.parse`. Escape `</` como `<\/` dentro do JSON. Não crie arquivo de dados separado nem use `fetch`, que o Chrome bloqueia em `file://`.
- O botão **Atualizar** (ícone de recarregar) grava o estado e a data/quantidade da coleta atual, e recarrega a página com `location.reload()`. Ao reabrir, restaura o estado e informa "Dados atualizados." ou "Sem alterações desde {data}." conforme a coleta mudou ou não. Exibe a data/hora da coleta junto ao botão.
- Mantenha o estado de busca, filtros, ordenação, página e seções abertas em um objeto único, gravado em `localStorage` (chave com o nome do relatório) dentro de `try/catch`, e também no hash da URL como reserva. Ao abrir ou atualizar, restaure esse estado; valores de filtro que não existam mais nos dados novos são descartados e o aviso "filtro removido: X" é exibido.
- Inclua também um botão **Limpar filtros**, separado do Atualizar.
- O botão não consulta o SPA. Para dados novos, o Claude refaz a coleta e **regrava o bloco de dados do mesmo .html** (mantendo o nome do arquivo); o usuário então clica em Atualizar na aba já aberta. Informe isso no rodapé do relatório.
- Teste na entrega: aplique filtros, altere a coleta no arquivo, clique em Atualizar e confirme dados novos com filtros mantidos.
