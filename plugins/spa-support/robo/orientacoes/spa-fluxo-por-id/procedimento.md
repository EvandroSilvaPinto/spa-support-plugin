Use o contexto que o robô devolver da aba do SPA no Edge para a consulta ou a conferência da alteração.

Use a interface do SPA na sessão autenticada do navegador, em modo de consulta. Trabalhe apenas com cadastros de configuração. Dispense banco de dados, conteúdo de processos e alterações.

Aceite número ou FLU seguido de dígitos, interpretando os zeros à esquerda como formatação. No catálogo Fluxos de Trabalho, procure o link cujo destino termina exatamente em /flows/{id}. Se necessário, abra a ficha na mesma instância usando o padrão de endereço confirmado no catálogo. Confira o código FLU e o campo Nome em Dados do fluxo.

Responda em uma frase, por exemplo: “O fluxo de ID **{id}** se chama **{nome oficial}**.” Acrescente o link da ficha verificada. Se a sessão, a permissão ou a abrangência da busca impedir a confirmação, descreva o limite observado. Nunca atribua um ID por semelhança ou a partir de um exemplo anterior.

## Vários itens

Se o pedido repetir esta rotina para dois ou mais itens com valores diferentes, use `spa-lote` com `rotina: spa-fluxo-por-id` em vez de chamar a rotina item a item.
