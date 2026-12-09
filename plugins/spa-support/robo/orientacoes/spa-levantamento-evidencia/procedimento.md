# SPA — Levantamento de evidência e documento de manutenção

Use o robô em modo de leitura no SPA e no Errbit para confirmar o comportamento, reunir evidências e preparar o rascunho da Especificação de manutenção. Trabalhe em português.

Modelo (nunca editar o original): https://docs.google.com/document/d/1Bw3QjyIPRp5XUbr2m89v8DrcO6iEfIZnv9xREAyxTiU

Errbit: o endereço não faz parte deste pacote. Use a aba do Errbit já aberta no Edge ou o endereço informado pelo usuário nesta conversa.

## Escopo

- Serve para **manutenção** (erro, bug ou ação pontual sem implementação). Melhoria ou mudança de comportamento padrão não entra neste documento; se o caso parecer melhoria, avise o usuário antes de montar.
- Só preenche valores da demanda. Não altera a estrutura, as instruções nem os títulos do modelo.
- Entregue o documento e as evidências ao solicitante. Não abra nem protocole o chamado: o registro fica com o solicitante.
- Não altera processos, fluxos ou cadastros do SPA para reproduzir o problema. Não resolve, ignora nem apaga erros no Errbit.

## Passos

1. **Contexto.** Use a aba do SPA já aberta no Edge. Informe usuário conectado e mesa (bloco acima). Anote domínio/cliente, nome e ID do fluxo (flow_id/FLU), nome e ID do passo (step_id/STP), filtros relevantes e URL da tela. Nos casos de fluxo ou formulário, registre os IDs disponíveis em **Problemática da solicitação**; inclua a URL direta da configuração do passo em **Links das telas**, separada do caminho de reprodução. Se a URL for inferida de uma rota conhecida e não tiver sido aberta, marque-a como não verificada. Não invente identificadores ou URLs.
2. **Reproduzir e medir (leitura).** Confira o comportamento relatado na própria tela, com números e valores reais: contagem de cartões, soma de cabeçalhos, ordem exibida, campos preenchidos. Compare com o que seria o esperado e registre o que não foi possível checar (por exemplo, apenas as primeiras páginas carregadas). Se a lista carrega por rolagem, diga quantos itens foram carregados.
3. **Padrão e causa provável.** Procure o padrão que explica os casos (fronteira de paginação, ordenação como texto, campo vazio...). Descreva a causa como **hipótese**; não afirme sem ler o código. Para cenários de formulário, compare os modos afetado e esperado (por exemplo, execução em massa e individual do mesmo passo). Nomeie o componente com seu rótulo e sua posição na tela. Diferencie componente ausente de componente exibido que não carrega conteúdo. Registre avisos paralelos separadamente, sem atribuir causa sem evidência.
4. **Errbit.** Siga a seção abaixo sempre que houver chance de log.
5. **Rascunho.** Organize os campos devolvidos pelo robô conforme o [modelo](references/modelo-documento.md) e apresente o rascunho para o usuário revisar.
6. **Documento.** Após a revisão, entregue instruções para o usuário fazer e preencher uma cópia do modelo no Google Docs. A criação da cópia é uma etapa manual nesta versão.
7. **Entrega.** Informe o contexto (usuário e mesa), o que foi observado, o que é hipótese, as lacunas da verificação, o resultado do Errbit e a classificação. Se o usuário informar a URL da cópia, inclua esse vínculo como fornecido pelo usuário.

## Conferência no Errbit

**Quando consultar.** Consulte quando o caso puder deixar rastro: erro ou mensagem de falha na tela, tela em branco ou carregamento infinito, ação que não salva ou não grava, botão sem efeito, requisição que falha (HTTP 4xx/5xx no console ou na rede), integração externa, script/automação que não executou, ou dado que "some". Para defeito puramente visual ou de regra (contagem, ordem, texto), consulte apenas se houver erro visível, e registre "Não há" quando nada indicar exceção. Em caso de dúvida, faça a busca rápida abaixo; ela é de leitura.

**Como consultar.**
1. Use `check_errbit` no comando do robô. Se o robô não reconhecer a aba, peça que o usuário abra o Errbit no Edge e informe a URL se necessário. Se pedir login, o usuário o conclui.
2. Escolha o app do cliente/ambiente correto (por exemplo o da procuradoria em questão). Se houver mais de um candidato, pergunte qual.
3. Use as informações que o robô devolver sobre o app, período e links. Quando o robô não conseguir acessar um filtro ou o detalhe do erro, peça ao usuário que deixe a tela correta aberta no Edge e execute o robô novamente.
4. Registre como observado somente o que o robô conseguiu verificar, incluindo a URL do erro quando disponível. Não copie parâmetros, cookies, sessões nem dados pessoais de processos para o documento.
5. Se a correspondência for incerta, descreva como **possível** e explique por que (horário, rota, mensagem), sem afirmar relação causal.

**No documento.** Em "Link do Errbit", coloque a URL do erro e uma frase com a relação com o problema. Se a busca não achou nada, escreva: "Não há. Não foi encontrado erro correspondente no Errbit (app X, período Y) e não foi observada exceção na tela." Se não houve consulta, escreva: "Não há. Não foi observado erro ou exceção na tela; o defeito é apenas {descrição}." Nunca invente link.

**Limites.** Somente leitura: não marque como resolvido, não ignore, não apague nem comente. Se o acesso estiver bloqueado ou o app não existir, registre "não consultado: {motivo}" no relato ao usuário e na seção do documento.

## Cuidados

- Distinga **observado**, **hipótese** e **não verificado** no texto do documento e na resposta.
- Requisitos funcionais e regras de negócio descrevem o comportamento esperado que o usuário pediu; se foram deduzidos por você, avise o usuário para revisar.
- Imagem: identifique o que cada print mostra, **comportamento esperado** ou **falha observada**. Se houver apenas um print do comportamento esperado, use-o como referência e descreva o defeito separadamente como relatado, salvo se ele tiver sido verificado em outra fonte. Se o usuário limitar a evidência a esse print, não procure outra captura. Não diga que uma imagem do cenário esperado demonstra a falha. Omita dados alheios à demanda.
- Links de telas: cada link precisa descrever a relação direta com o problema. Informe de qual mesa/usuário o link funciona.
- Não envie o documento a ninguém nem altere o compartilhamento sem pedido do usuário.
