---
name: spa-mover-processos
description: Transferir um lote de procedures entre usuários do SPA ou equilibrar a quantidade por responsável, usando Mover processos e a atualização do responsável original em Ações → Script.
---

# Mover processos entre responsáveis

Se o pedido for listar IDs ou preparar o lote, entregue a lista. Para uma transferência solicitada, use a sessão autorizada do SPA e mantenha o mesmo ambiente, destinatário e conjunto de procedures nas duas etapas.

## Definir o lote

- Quando o operador fornecer as procedures, use esses IDs internos. Aceite somente inteiros positivos, remova duplicatas e confira a quantidade. Número judicial, número SPA e ID da pessoa identificam entidades diferentes.
- Para dividir a carga, atualize a consulta com os critérios do pedido. Confira o passo atual pelo código e a data no campo **Recebido**. Colete todas as páginas e conte IDs distintos por responsável. Se a paginação mudar durante a coleta, reconcilie os IDs antes de mover.
- Para duas pessoas, transfira da maior carga para a menor a metade inteira da diferença. Se a diferença for zero ou um, a distribuição já é a mais próxima possível. Respeite prioridades indicadas. Na ausência delas, escolha os recebidos há mais tempo, com desempate pelo ID.
- Identifique o destino por nome completo e obtenha o ID de **Person** correspondente ao mesmo usuário e ambiente. Resolva qualquer homônimo ou identidade desconhecida antes da movimentação.

## Mover o lote pela interface

1. Em **Mover processos → Consulta SQL**, monte o filtro com os IDs validados. Exemplo fictício: `id in (101, 202)`. Use apenas a expressão do filtro.
2. Clique em **Pesquisar**. Compare os IDs retornados com os pedidos e confira o responsável de origem e o último andamento aplicável. Se um item mudou de responsável ou passo, reconcilie o lote. Selecione apenas os registros conferidos, inclusive ao paginar.
3. Em **Mover para o Responsável**, selecione o usuário de destino. Para uma troca somente de responsável, deixe **Mover para o Passo** vazio. Use **Mover Processos** e confira quais fichas passaram efetivamente ao destino. Se a resposta for parcial ou incerta, consulte os IDs antes de repetir a operação.

## Alinhar o responsável original

Em **Novo Processo → Ações → Script**, substitua os valores fictícios abaixo pelo ID da pessoa conferida e pelos IDs cuja transferência ao destino já foi verificada. O modelo usa uma transação para que uma falha em uma ficha desfaça as alterações desta etapa.

```ruby
person_id = 303
procedure_ids = [101, 202]

user = Person.find(person_id).user
raise "Pessoa de destino sem usuário vinculado" unless user

Procedure.transaction do
  procedures = Procedure.lock.find(procedure_ids.uniq.sort)
  procedures.each do |procedure|
    next if procedure.original_responsible == user
    procedure.update!(original_responsible: user)
  end
end
```

Confira o responsável original por releitura dos mesmos IDs (por exemplo, `Procedure.find(procedure_ids.uniq).all? { |p| p.original_responsible == user }`). Reconsulte a distribuição pelo responsável atual e relate o lote efetivamente movido, as contagens e eventuais pendências. Se a segunda etapa falhar, a transferência feita pela interface pode já ter ocorrido. Retome pela conferência do destino e execute somente a etapa pendente.
