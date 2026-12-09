---
name: spa-redundancia-atributo
description: Consulta Origens dos atributos de fluxo do SPA, verifica variáveis de negócio equivalentes, sugere adicionar a variável e retirar referências redundantes e gera HTML interativo Referências por fluxo.
---

# Redundância de atributos em Origens

Use para um fluxo, um conjunto de fichas ou todos os fluxos, conforme o pedido. A entrega padrão é a revisão em leitura e a proposta por ficha. Para navegar e aplicar mudanças autorizadas, use a skill spa-fluxos. Para a entrega, siga spa-relatorio com o modelo compacto desta skill.

## Conferência no SPA

1. Identifique usuário, mesa, órgão e ambiente na sessão aberta. Em cada ficha de atributo do fluxo, leia Origens e registre as referências atuais, incluindo as variáveis já selecionadas. Se houver inventário anterior, reutilize-o para localizar fichas e confirme no SPA o estado relevante.
2. Para cada atributo de passo em Origens, confira **Valores e integração → Variável de negócio** ou a associação do atributo no catálogo. Em **Variáveis**, obtenha **Nome**, **Descrição** e **ID**. Use o catálogo Variáveis do mesmo ambiente, pelo caminho `/variables`.
3. Compare o dado esperado pela ficha com o valor fornecido pelo atributo e pela variável. Considere a definição da variável, processos associados, ordem e alternativas de origem. Se precisar consultar processos, abra apenas os detalhes. Nome parecido ou coincidência em um processo isolado não comprova equivalência.
4. Se a variável correta ainda não estiver selecionada, busque pelo **Nome** e pela **Descrição** em Origens. Percorra os resultados pertinentes, que podem exibir atributos antes de **Variáveis de negócio**. Confirme a categoria e a identidade da opção pelo ID sempre que exposto. Se uma busca funcionar, registre o termo que encontrou a opção.

## Decisão por referência

| Evidência | Proposta |
| --- | --- |
| Valor equivalente e variável já selecionada | Manter a variável como origem padrão e retirar a referência redundante. |
| Valor equivalente e variável disponível | Adicionar a variável e retirar as referências que ela substitui no mesmo salvamento. |
| A origem fornece outro dado e a ficha já tem a variável correta | Sugerir retirada da origem incompatível, com justificativa. Número judicial em uma ficha Número SPA é um exemplo. |
| A origem fornece outro dado e falta definir ou localizar a variável correta | Buscar a variável pelo Nome e pela Descrição. Preservar a configuração se o dado correto continuar indefinido ou a opção não aparecer. |
| Ficha inexistente, divergência ou verificação interrompida | Registrar a condição observada e a ficha afetada. |

Preserve origens que forneçam dados distintos ou alternativas intencionais. Registre os termos testados e o motivo quando a recomendação ficar pendente. Em pedidos de execução, apresente o lote e as mudanças concretas antes de editar, seguindo a confirmação da skill spa-fluxos. Releia as origens antes de salvar, reabra a ficha depois e confirme o conjunto final. Se o resultado for incerto, reabra antes de repetir. Verificar a ficha comprova a configuração gravada. O recálculo em processos existentes exige evidência própria.

## HTML interativo

Use [o modelo Referências por fluxo](assets/referencias-por-fluxo.html). Copie para um arquivo HTML de entrega e substitua apenas o conteúdo do script JSON identificado por `dados`. Serialize com um encoder JSON e escape `</` como `<\/`. Os filtros são derivados dos registros. Em atualizações, preserve o caminho do HTML entregue.

- Campos de coleta: `fonte`, `orgao`, `ambiente` (URL-base HTTPS), `referencia` (data e fuso), `cobertura` (escopo e lacunas) e `registros`.
- Cada registro é uma lista de sete textos, na ordem: fluxo com código FLU, atributo do fluxo com ID, referência em Origens, variável com Nome/Descrição/ID, situação, ID numérico do atributo de origem ou vazio, proposta ou evidência.
- Use situações que distingam sugestão, busca sem opção, equivalência indefinida, origem incompatível e alteração verificada. Quando houver várias referências na mesma ficha, use uma linha por referência.
- Confira o total da tabela com o levantamento e valide busca, filtros, ordenação, exportação e recarga com os filtros mantidos. Entregue o HTML com link clicável.
