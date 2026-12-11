# Responsável Original

Use o contexto que o robô devolver da aba do SPA no Edge para a consulta ou a conferência da alteração.

Peça obrigatoriamente ao usuário o número da **People** (ID de `Person`) do usuário de destino e o(s) ID(s) interno(s) das **procedures** para preencher o script padrão. Se ambos já estiverem explicitamente informados no pedido, use esses valores; peça qualquer dado ausente ou ambíguo antes de preencher. Não deduza esses IDs pelo nome do usuário nem confunda People com ID de User ou procedure com número judicial/SPA.

Aceite somente inteiros positivos. Para várias procedures, preencha a lista com os IDs separados por vírgulas. Substitua `people` pelo número da People informado e `procedure_id` pelo(s) ID(s) informado(s), mantendo o restante do script:

```ruby
user = Person.find(people).user
procedures = [procedure_id]

procedures.each do |p|
  Procedure.find(p).update!(original_responsible: user)
end
```

O [procedimento de scripts](../spa-script/procedimento.md) detalha os campos do formulário:

- **Script:** o script padrão acima com os números fornecidos.
- **Script de:** `Responsável Original`.
- **Conclusão:** `Salvar` (executa o script imediatamente).

Siga a conferência do editor, referência, data, hora e opções disponíveis exigida por `spa-script`. Apresente o script final, People, IDs das procedures e a opção **Salvar** na conferência e aguarde confirmação explícita antes de preencher ou salvar. Se a conferência já confirmada abranger essas etapas e valores, prossiga dentro desse escopo. **No SPA, Salvar executa o script imediatamente:** o responsável original das procedures é alterado nesse momento. Informe esse efeito na conferência e não diga que o script ficará aguardando execução. Acione somente **Salvar**, uma única vez; não salve o mesmo script de novo para executá-lo. Se não houver essa opção ou ela estiver desabilitada, informe o impedimento. Relate a confirmação ou o erro apresentado pelo SPA e, em resultado incerto, consulte o estado das procedures antes de repetir.

## Vários itens

Se o pedido repetir esta rotina para dois ou mais itens com valores diferentes, use `spa-lote` com `rotina: spa-responsavel-original` em vez de chamar a rotina item a item.
