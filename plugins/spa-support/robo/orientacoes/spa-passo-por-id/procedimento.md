Use o contexto que o robô devolver da aba do SPA no Edge para a consulta ou a conferência da alteração.

Use a interface do SPA na sessão autenticada do navegador, em modo de consulta. Trabalhe apenas com cadastros de configuração. Dispense banco de dados, conteúdo de processos e alterações.

Aceite número ou STP seguido de dígitos. Se o fluxo for conhecido, filtre Passos do fluxo pelo código STP com seis dígitos e confira a primeira coluna da linha. Ignore ocorrências apenas em Próximos passos. Sem o fluxo, use um link de ficha de passo da mesma instância como modelo para abrir o ID solicitado. Confira o código e o nome na ficha. Informe o fluxo somente quando o vínculo estiver visível.

Responda em uma frase, por exemplo: “O passo de ID **{id}** se chama **{nome oficial}**.” Acrescente o link da ficha verificada. Se a sessão, a permissão ou a abrangência da busca impedir a confirmação, descreva o limite observado. Nunca atribua um ID por semelhança ou a partir de um exemplo anterior.

## Vários itens

Se o pedido repetir esta rotina para dois ou mais itens com valores diferentes, use `spa-lote` com `rotina: spa-passo-por-id` em vez de chamar a rotina item a item.
