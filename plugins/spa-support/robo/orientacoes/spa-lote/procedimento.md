# Lote de tarefas repetitivas

Divisão do trabalho: **a IA decide, o robô repete.** A IA entende o pedido, escolhe a rotina, escreve o modelo uma única vez e aponta os dados. O robô gera cada item, navega, preenche, confere, executa e resume. Não chame a rotina item a item nem leia os resultados um por um.

1. Execute `sessao` e informe usuário conectado e mesa, como em qualquer rotina.
2. Identifique a rotina repetida e monte o modelo com os parâmetros dela (veja `orientacao --rotina <rotina>` se não os conhecer). Use marcadores `{{coluna}}` para o que varia por item. Em scripts Ruby, `#{...}` continua sendo interpolação do Ruby; só `{{...}}` é substituído pelo robô.
3. Se os dados vieram em planilha, CSV ou lista colada, grave-os (ou use o arquivo do usuário) e passe `dados_arquivo`. Para poucos itens, use `dados` direto. Para planilhas `.xlsx`, salve uma cópia em CSV antes.
4. Prefira menos itens maiores quando a rotina aceitar lista: `spa-responsavel-original`, `spa-mover-processos` e `spa-script` com `operacao: armazenar` já recebem vários `procedure_ids` em um só item. Use o lote para variar o que a rotina não aceita em lista (People diferentes, destinos diferentes, scripts diferentes).
5. **Consultas:** uma chamada. Peça só os `campos` necessários para responder; o resultado completo fica no `arquivo`. Se precisar mostrar uma tabela grande, gere `spa-relatorio` a partir desse arquivo em vez de reescrever as linhas.
6. **Alterações:** primeira chamada sem `confirmacao`. Se voltar `lote_com_pendencias`, corrija só os itens listados e confira de novo. Se voltar `aguardando_confirmacao`, apresente ao usuário a rotina, o total, o exemplo do item 1 e o efeito esperado, e envie a segunda chamada só com `{"confirmacao": "<token>"}`. Avise que a janela do robô lista todos os itens e que a execução só começa com **Autorizar**.
7. Relate a contagem final e apenas os itens com falha. Em `lote_interrompido`, explique a falha, confira o estado no SPA do item que parou e, se o usuário quiser continuar, use `{"retomar_de": "<arquivo>"}`; isso gera uma nova conferência só dos itens não executados.

Uma autorização vale para um único lote e uma única execução. Se o escopo mudar, gere nova conferência. Nunca repita um item com resultado incerto sem consultar o estado antes.
