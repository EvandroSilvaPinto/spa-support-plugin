# Artefatos offline

Estes utilitários só leem o arquivo indicado e geram saída local. Não abrem navegador nem conectam ao SPA. Requerem Node 24.

- Relatório HTML: `node tools/relatorio.mjs dados.json relatorio.html`. Campos: `titulo`, `orgao`, `ambiente` (origem), `fonte`, `referencia`, `colunas` e `registros` (listas alinhadas), `filtros`, `criterios`, `tipos`, `id_coluna` e `total_esperado`. Opcional: `links` no formato linha → coluna → lista de URLs. Para texto, use `secoes: [{title,text}]` em vez de registros.
- Atualizar o mesmo HTML: mesmo comando e `--atualizar`. Só substitui um relatório do modelo atual; o botão Atualizar da página recarrega a coleta sem acessar o SPA. Confira os filtros, CSV e impressão na entrega.
- BI: use saída `.zip` para gerar `Code.gs`, `BI.html` e `appsscript.json`. O manifesto começa como privado. Revise a audiência antes de publicar; não compartilhe automaticamente. Atualizar uma publicação exige aprovar os dados e atualizar a implantação no Apps Script.
- Referências por fluxo: passe `--redundancia` para gerar HTML de Origens. Use sete campos por linha: código do atributo, nome, origem, variável, fluxo, ID do fluxo ou vazio, e observação. Confira a estrutura com o [modelo](../skills/spa-redundancia-atributo/assets/referencias-por-fluxo.html).
- Prévia de lote: `node tools/lote.mjs plano.json`. Informe `operacao`, `ambiente` HTTPS, `itens: [{id,antes,depois}]`, cada valor opcional ausente como `null` quando relevante. Não inclui cookies, comandos, scripts nem execução; use o SPA para conferir/reconciliar os estados.
