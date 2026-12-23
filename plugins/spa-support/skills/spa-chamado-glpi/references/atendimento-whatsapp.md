# Atendimento no WhatsApp Web → chamado e solução no GLPI

Registra no GLPI um atendimento feito a um usuário do SPA. O chamado é feito em duas etapas, cada uma com conferência antes da ação:

1. **Problema:** criar o chamado com a queixa do usuário (título, descrição no texto padrão, tipo, categoria, requerente e atribuído).
2. **Solução:** em outra interação, quando o usuário informar o que foi feito, adicionar a solução no chamado e salvar.

Não junte as duas etapas. Se o usuário pedir só o problema, a descrição não deve trazer a solução, mesmo que ela apareça na conversa.

Antes de criar, pesquise no GLPI se já existe chamado para o mesmo atendimento; se existir, mostre-o e pergunte como seguir.

Trabalhe em português, no navegador autorizado pelo host, em abas novas. O WhatsApp Web e o SPA são usados só para leitura: **nunca envie mensagens no WhatsApp** e não altere nada no SPA.

## Regra 1: dado não informado → consultar no SPA ou perguntar

Para cada campo abaixo, use o valor dito pelo usuário. Quando o valor não foi dito:

- **Se for possível confirmar no SPA ou na conversa** (nome completo e e-mail do requerente, números e links de processos, nome do procurador, núcleo, passo, fluxo), consulte em modo de leitura e diga de onde o valor veio. Para pessoas, use as skills `spa-pessoa-por-nome`, `spa-pessoa-por-people` ou `spa-pessoa-por-id`; para passo e fluxo, `spa-passo-por-nome` e `spa-fluxo-por-nome`.
- **Se não houver como consultar**, pergunte ao usuário antes de continuar. Não invente nem deduza.

| Campo | Origem esperada | Sem informação |
|---|---|---|
| Entidade (cliente) | Pedido do usuário (ex.: "base da procuradoria X") | Perguntar |
| Conversa de origem | Número do WhatsApp e data ("hoje", "ontem") | Perguntar o número e o período |
| Título | Causa da queixa, deduzida da conversa | Propor e pedir para conferir |
| Descrição | Queixa do usuário, no texto padrão do GLPI | Montar a partir da conversa e pedir para conferir |
| Tipo | Pedido do usuário | Aplicar a regra de tipo abaixo; perguntar só se o caso não se encaixar |
| Categoria | Pedido do usuário | Pesquisar as opções e pedir para escolher |
| Requerente | Pedido do usuário | Pegar o nome no contato do WhatsApp, confirmar no SPA e pedir para conferir |
| Atribuído | Pedido do usuário ("eu" = usuário conectado no GLPI) | Perguntar |
| Paliativo e solução | Relato do usuário | Perguntar; não deduzir a solução só pela conversa |

**Regra de tipo:**

- **Requisição:** melhoria no sistema.
- **Incidente:** qualquer alteração no fluxo (ex.: configurar passo, ator ou regra), erro ou bug.

Quando o GLPI mostrar homônimos (requerente, atribuído, categoria), mostre as opções com o identificador `(ID)` e o e-mail exibido e pergunte qual é. Se nenhuma bater com o nome informado, pergunte antes de escolher.

## Regra 2: conferir antes de cada ação

Antes de qualquer clique que grava no GLPI (**Adicionar** o chamado, **Adicionar** a solução, **Salvar**), mostre ao usuário o que vai ser gravado e espere um sim explícito:

- **Chamado:** entidade, título, tipo, categoria (caminho completo e ID), requerente (nome, ID e e-mail), atribuído e a descrição resumida em tópicos.
- **Solução:** o texto da solução e o status esperado depois de gravar (Solucionado).
- **Salvar:** os campos da lateral que serão gravados, chamando atenção para valores que mudaram sozinhos (ver Cuidados).

Termine a conferência com uma única pergunta, por exemplo: "Posso clicar em Adicionar para criar o chamado no GLPI com esses dados?". Uma aprovação vale só para a ação conferida; a próxima ação precisa de nova conferência, mesmo que o pedido inicial já diga "adicionar" ou "salvar".

## Etapa 1: ler a conversa no WhatsApp Web

1. Abra `https://web.whatsapp.com/send?phone={DDI}{DDD}{número}` (só dígitos, ex.: `5565900000000`). Isso só abre a conversa; não envie nada. O carregamento pode levar mais de 20 segundos.
2. A lista de mensagens é virtualizada: só as mensagens próximas da tela ficam no DOM. Role o painel da conversa em etapas e vá juntando as mensagens pelo atributo `data-pre-plain-text`, que traz `[hora, data] remetente:`. Filtre pela data pedida.
3. Separe: queixa do usuário, processos citados (links `spa.../procedures/{id}`), pessoas citadas, paliativo feito pelo analista e, à parte, a solução, se já houver.
4. Se a conversa do período pedido começar antes ou houver pedidos parecidos em outros dias, avise o usuário e diga o que ficou de fora.

## Etapa 2: criar o chamado no GLPI

GLPI: o endereço não faz parte deste pacote. Use a aba do GLPI já aberta no Chrome ou o endereço informado pelo usuário nesta conversa; sem nenhum dos dois, pergunte. O novo chamado fica em `{endereço do GLPI}/front/ticket.form.php`. Se pedir login, peça para o usuário entrar; não digite credenciais.

1. **Entidade:** clique no campo Entidade, digite parte do nome do cliente (ex.: a UF ou o nome do órgão) e escolha a entidade em Base › Core › Clientes. Confira a faixa "Chamado será adicionado na entidade". Trocar a entidade recarrega o formulário e o modelo da descrição.
2. **Título:** a causa da queixa, de forma objetiva (ex.: "Redistribuição para o Núcleo X não exibe o procurador responsável para seleção").
3. **Descrição:** mantenha o texto padrão da entidade e preencha cada seção. Modelo observado em procuradorias:
   - **Descrição do chamado:** quem relatou, por onde, o que acontece, onde (ação/passo/núcleo), o impacto e o paliativo usado.
   - **Número de processo para atendimento:** os links dos processos, um por linha.
   - **Informações adicionais:** canal e data da solicitação.
   - **Dados do usuário:** nome completo e e-mail do requerente.

   O editor é TinyMCE. Leia o modelo com `tinymce.get()` (editor cujo id começa com `content_`) e grave com `setContent` + `save()`. O id do editor muda quando o formulário recarrega (entidade, categoria, atores): busque o editor de novo antes de cada alteração.
4. **Tipo:** selecione conforme a regra de tipo (Regra 1) e confira o valor; Incidente é o padrão do formulário.
5. **Categoria:** abra o campo e pesquise por palavra-chave (ex.: "distrib", "redistrib", nome do cliente). Mostre as opções relevantes com o caminho completo e o ID e peça para escolher, se o usuário não tiver definido. Pode haver uma categoria geral (ex.: `PROCESSOS › MEUS PROCESSOS › PASSO NÃO DISPONÍVEL › FALHA NA REDISTRIBUIÇÃO`) e outra própria da entidade (ex.: `CATEGORIA DO SERVIÇO › COLETA DE ERRO / FALHA › DISTRIBUIÇÃO DE PROCESSOS`); mostre as duas quando existirem.
6. **Requerente e Atribuído:** na seção Atores, pesquise pelo sobrenome para reduzir homônimos e escolha pela opção que mostra ID e e-mail. Cada escolha recarrega a seção: busque os campos de novo antes da próxima.
7. **Verificar antes de conferir:** leia o `FormData` do formulário e confirme `name`, `entities_id`, `type`, `itilcategories_id` e `_actors` (requester e assign). Confira também o final da descrição.
8. **Conferência (Regra 2)** e, com o sim, clique em **Adicionar** (botão inferior direito). Confirme pela mensagem "Item adicionado com sucesso" e anote o número do chamado e o link `ticket.form.php?id={número}`.

## Etapa 3: adicionar a solução

1. Abra o chamado. No rodapé, abra a seta ao lado de **Responder** e escolha **Adicionar uma solução**.
2. Escreva a solução a partir do relato do usuário, em parágrafos: o que foi conferido, o que foi reconfigurado ou corrigido, a partir de quando vale, o paliativo já feito e o aviso dado ao usuário. Não acrescente causa técnica que o usuário não informou. Use o editor visível cujo id começa com `solution_content_`.
3. **Conferência (Regra 2)** e, com o sim, clique em **Adicionar** do formulário da solução e confirme a mensagem de sucesso, o status **Solucionado** e a Data da solução.
4. Se o usuário pedir **Salvar**, faça a conferência (Regra 2) e, com o sim, clique em **Salvar** (inferior direito) e confirme que a página recarregou e que os valores ficaram como esperado.

## Cuidados

- **Acompanhamento automático:** ao criar o chamado, o GLPI pode incluir sozinho um acompanhamento em nome do analista avisando o requerente. Diga isso ao usuário; não é texto da skill.
- **Campos que mudam sozinhos:** depois de criar o chamado, regras do GLPI podem alterar campos (ex.: Prioridade de Média para Muito baixa). Antes de Salvar, aponte qualquer diferença em relação ao que foi conferido e pergunte se deve ajustar.
- **Notificações:** se o GLPI avisar que as notificações estão desabilitadas, só informe; não as reative sem pedido.
- Não copie para o chamado dados pessoais além de nome e e-mail do requerente, nem trechos da conversa que não tratem da demanda.
- Não abra, edite ou feche outros chamados. Feche as abas que você criou, a menos que o usuário queira mantê-las.

## Entrega

Informe: número e link do chamado, entidade, categoria, requerente, atribuído, status, o que o GLPI fez sozinho (acompanhamento, mudança de campos) e o que ficou de fora da descrição. Na etapa da solução, informe também o número da solução e a data registrada.
