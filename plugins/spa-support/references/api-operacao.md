# Consultas operacionais pela API local

Use a API SPA 0.5.0 ou posterior na sessão dedicada do Chrome. Execute `node` 24+ com o caminho completo de `tools/consultar-operacao.mjs`, relativo à raiz do plugin. O comando usa o token local automaticamente. Trabalhe somente com os IDs e campos pedidos.

| Argumentos após o script | Resultado |
| --- | --- |
| `inventario <fluxo> passos 1` | Passos do fluxo. Use `atores` ou `variaveis` para consultar essas seções |
| `inventario <fluxo> atributos 1 <passo>` | Atributos do formulário, com código ATR e variável visível |
| `inventario <fluxo> origens 1` | Atributos do fluxo com o ID necessário para ler Origens |
| `inventario <fluxo> origens 1 <variável>` | Origens selecionadas no editor, com o ID da referência |
| `sessao mesa` ou `sessao mesa nome "Nome"` | Conta e opções do seletor em /workspace |
| `sessao usuario id <ID>` ou `sessao usuario nome "Nome"` | Opções do seletor Entrar como |
| `coleta <id,id> <campo,campo>` | Até seis procedures e as colunas pedidas |
| `coleta <id,id> <campo,campo> <dados.json> "Título"` | Grava uma nova coleta e imprime caminho e contagens |

Campos da coleta: `numero`, `numero_spa`, `status`, `fase`, `data_distribuicao`, `passo`, `responsavel_atual`, `responsavel_original`. `null` significa campo não confirmado. Confira o rótulo na ficha antes de concluir ou alterar. A saída de arquivo aceita até 500 IDs distintos em lotes de até 20. Abra as próximas páginas do inventário apenas quando `proxima` estiver presente. `mais` pede um filtro mais preciso. `parcial`, `pendentes`, seletor indisponível ou uma resposta inconclusiva exigem conferência na interface ou na fonte autorizada aplicável.

Confira conta, ambiente e alvo na aba onde a operação seria executada. A mesa informada pela API vem da abertura padrão de /workspace. Use [contexto e conferência](operacao.md) e aguarde confirmação explícita antes de tocar em controles que alteram configuração, processo ou sessão. As consultas desta página são de leitura.
