# SPA Support

Plugin de suporte para configurar fluxos do **SPA Coreplan pela interface do navegador**, com dezesseis skills para configuração de fluxos, consultas por nome ou ID, movimentação de processos, responsável original, scripts, tarefas repetitivas em lote, relatórios e levantamento de evidências para demandas de manutenção. Compatível com o empacotamento do Codex e do Claude Code.

As skills chamam o robô Python empacotado com o plugin para abrir o SPA no Google Chrome e executar as operações pelo perfil persistente do robô. Para habilitar a execução local, prepare o Python e o Chrome conforme o [guia do robô](plugins/spa-support/robo/USO.md).

## Conferência antes de executar — versão 0.10.1

Todas as skills trazem a regra obrigatória de apresentar ao usuário, na conversa, o resumo do que será alterado — itens afetados, valores atuais e novos, opções marcadas ou em branco — e só executar após a confirmação explícita dele. Consultas somente leitura continuam diretas.

## Tarefas repetitivas em lote — versão 0.10.0

A skill `spa-lote` divide o trabalho entre a IA e o robô: a IA escreve o modelo da tarefa uma vez, com marcadores `{{coluna}}`, e aponta os dados (lista, `.csv` ou `.json`); o robô gera os itens, confere todos na mesma sessão do navegador e devolve só contagens e falhas. O resultado completo fica em `%LOCALAPPDATA%\SPA Support\lotes`. Isso reduz as chamadas e o texto que a IA precisa ler quando a mesma rotina roda para vários itens.

- **Consultas** rodam direto. O parâmetro `campos` limita o que volta para a IA.
- **Alterações** são conferidas primeiro, sem alterar nada. A segunda chamada envia só o token da conferência; o robô abre **uma** janela com todos os itens e, após **Autorizar**, executa cada item somente se a tela e a sessão continuarem iguais ao conferido. Resultado incerto interrompe o lote, e `retomar_de` confere e executa só o que faltou.
- No lote, `spa-script` aceita a conclusão **Salvar**, que executa cada script autorizado. Fora do lote, um script livre continua sendo apenas preenchido.
- O comando `orientacao` passa a devolver só as regras essenciais e os parâmetros da rotina pedida. Instalação, endereços, login e cobertura ficam em `orientacao --topico <nome>`, e o guia inteiro em `--completo`.

## Relatório BI no Google Apps Script — versão 0.9.5

`spa-relatorio` também gera um pacote `.zip` com `Code.gs`, `BI.html` e `appsscript.json` para publicar o relatório como App da Web no Google Apps Script. O [guia do robô](plugins/spa-support/robo/USO.md#apresentar-um-relatório-no-google-apps-script) descreve a publicação e a atualização.

## Robô no Google Chrome — versão 0.9.4

O plugin prepara o atalho **SPA Chrome (Robô)** na Área de Trabalho do Windows. No Antigravity, o atalho é criado no primeiro chat com o plugin habilitado. Para criá-lo durante uma instalação local, execute `python spa_robo.py instalar` na pasta do plugin.

O atalho usa um perfil exclusivo do Chrome. O robô encontra esse Chrome pela conexão local na porta 9222 e exibe as confirmações em uma aba. Quando o Chrome do atalho está fechado, o robô abre o perfil gerenciado.

O Chrome é o navegador padrão do robô. Ele abre um perfil próprio no Windows e reaproveita a sessão entre chamadas. Use `--navegador msedge` para abrir o perfil próprio no Edge ou `--sessao-atual` para conectar o perfil já aberto pelo usuário. Quando o SPA exibe o seletor da área de trabalho na página inicial ou em `/workspace`, a rotina de mesa usa esse seletor e verifica qual usuário continua conectado. Para entrar como outra pessoa, use `entrar_como: true` com a rotina de mesa.

- **Login padrão.** Cadastre usuário e senha uma vez em uma janela local. O Windows guarda a credencial e o robô a reutiliza quando precisa entrar pelo formulário de um endereço SPA autorizado, inclusive em Mato Grosso quando houver formulário próprio.
- **Google.** O robô reconhece o botão «Entrar com a conta Google» da PGE-MT e inicia a entrada pelo Google quando o login padrão está indisponível. Se o Google exigir escolha de conta, senha ou verificação, conclua a etapa no navegador. O comando aceita `--login google` para escolher essa entrada quando os dois métodos estão disponíveis.
- **Preferência por ambiente.** O comando `login-padrao --ambiente URL --login google` guarda o método para as próximas sessões daquele SPA. Ao omitir `--login` nesse comando, o robô informa o método configurado.
- **Seleção da conta Google.** O método `google_auto` seleciona a conta já disponível no navegador quando o e-mail corresponde ao usuário cadastrado para aquele SPA e o robô encontra uma única opção correspondente. O Google pode exigir verificação adicional.
- Em um perfil novo, o robô também informa o e-mail Google configurado na tela oficial de identificação.
- Se a conta Google usa um e-mail diferente do usuário do SPA, cadastre o e-mail com `login-padrao --ambiente URL --login google_auto --conta-google EMAIL`.
- Cadastre a senha específica da conta Google com `credencial-google-salvar --ambiente URL`. O robô guarda essa senha no Windows e a usa na etapa oficial de senha da conta confirmada. O Google pode exigir outras verificações.
- **Aprovação.** A janela local usa as cores do SPA e apresenta o nome da ação, a sessão atual e o que será feito. Os dados e botões usam fonte de pelo menos 13 pontos. Alterações de campo exibem os valores atuais e propostos. Use **Autorizar** para executar ou **Cancelar** para encerrar a conferência. Consultas e login automático seguem direto.
- As 16 skills informam qual rotina chamar. O robô fornece os parâmetros, o procedimento e as instruções de intervenção pelo comando orientacao. Cadastre uma URL do SPA com ambiente-salvar para reutilizá-la em futuras sessões.
- O comando `sessao` devolve o usuário conectado, a mesa quando exibida e o ambiente. O comando `capacidades` lista as rotinas Python disponíveis. A [referência de comandos](plugins/spa-support/robo/USO.md) descreve parâmetros, resultados e etapas ainda assistidas pelas skills.

## Redundância de atributos em Origens (0.8.0)

No Codex, use `$spa-support:spa-redundancia-atributo`. No Claude Code, use `/spa-support:spa-redundancia-atributo`. A skill consulta Origens, confere a equivalência das variáveis de negócio e sugere substituir referências redundantes. O HTML compacto abre na tabela **Referências por fluxo**, com busca, filtros e exportação CSV.

## Endereço do Errbit — versão 0.7.3

O pacote público deixou de trazer o endereço do Errbit. A skill `spa-levantamento-evidencia` usa a aba do Errbit já aberta no Chrome ou o endereço informado na conversa e, sem nenhum dos dois, pede o endereço.

## Responsável original — versão 0.7.2

A skill `spa-responsavel-original` agora avisa que, no SPA, **Salvar executa o script imediatamente**: o responsável original das procedures muda nesse momento. A conferência informa esse efeito, **Salvar** é acionado uma única vez e, se o resultado for incerto, o estado das procedures é consultado antes de repetir.

## Levantamento de evidência — versão 0.7.1

O documento agora registra os IDs do fluxo e do passo e a URL direta da configuração, quando disponíveis. Os prints são identificados como referência do comportamento esperado ou como evidência do defeito. Se só houver um print do cenário esperado, a falha fica descrita à parte, sem ser atribuída à imagem. O registro do chamado fica com o solicitante.

A nova skill `spa-levantamento-evidencia` confirma na tela do SPA um comportamento indevido, reúne números e valores reais e preenche uma cópia do modelo "Especificação de manutenção" no Google Docs para o dev. Quando o caso puder ter erro em log, consulta o Errbit, pela aba já aberta ou pelo endereço informado pelo usuário, em modo de leitura e registra a URL do erro ou "Não há". O rascunho é apresentado para confirmação antes de criar o documento.

Exemplo: `$spa-support:spa-levantamento-evidencia` no Codex ou `/spa-support:spa-levantamento-evidencia` no Claude Code, descrevendo o comportamento observado.

## Sessão e acesso à mesa — versão 0.6.3

Antes de cada consulta ou ação, as skills conferem e informam **usuário conectado** e **mesa em uso**. O perfil conectado é distinguido da mesa consultada; quando a página não exibe uma mesa, isso é indicado. Após uma troca, o novo contexto é confirmado e incluído no resultado.

A nova skill `spa-mesa-de` abre `/do_you_know_the_way` no domínio da sessão atual, pesquisa a pessoa no campo **The way**, solicita a escolha quando houver homônimos e usa **Gimme the way** para entrar. O acesso é conferido pelo perfil completo e pela mesa aberta.

## Consultas e confirmação — versão 0.6.2

Consultas, buscas, diagnóstico, comparações e relatórios em modo de leitura são executados diretamente, sem confirmação. Filtros de pesquisa, paginação e abertura de fichas fazem parte da consulta. Alterações, preenchimento de formulários de alteração, salvamento, movimentações e scripts exigem conferência dos dados e confirmação explícita antes da execução. A leitura necessária para preparar essa conferência também dispensa confirmação. Se o escopo aprovado mudar, uma nova conferência é apresentada.

## Catálogo de skills

No Codex, digite `$spa-support:` seguido do nome da skill. No Claude Code, use `/spa-support:` seguido do mesmo nome.

### Acesso à mesa de trabalho

| Pedido | Skill |
| --- | --- |
| Entre como esta pessoa e abra sua mesa no SPA. | `spa-mesa-de` |

Exemplo: `$spa-support:spa-mesa-de` seguido do nome da pessoa. A skill usa a sessão existente e pede distinção se mais de um usuário corresponder.

### Levantamento de evidência

| Pedido | Skill |
| --- | --- |
| Confira este defeito na tela, verifique o Errbit e monte o documento de manutenção para o dev. | `spa-levantamento-evidencia` |

### Configuração de fluxos

| Pedido | Skill |
| --- | --- |
| Como está configurado este fluxo? Preciso revisar atores, regras ou adaptar um passo. | `spa-fluxos` |

### Consultas por nome ou ID

| Pedido | Skill |
| --- | --- |
| Qual é o ID do fluxo pelo nome? | `spa-fluxo-por-nome` |
| Como se chama o fluxo com este ID ou código FLU? | `spa-fluxo-por-id` |
| Qual é o ID deste passo dentro do meu fluxo? | `spa-passo-por-nome` |
| Como se chama o passo com este ID ou código STP? | `spa-passo-por-id` |

A resposta inclui o nome oficial, o ID e o link da ficha consultada. Quando vários nomes correspondem à busca, a skill apresenta as opções.

### Consultas de pessoas — versão 0.6.0

| Pedido | Skill |
| --- | --- |
| Localize a pessoa pelo nome completo ou parcial. | `spa-pessoa-por-nome` |
| Localize a pessoa pelo People (ID da pessoa). | `spa-pessoa-por-people` |
| Localize a pessoa pelo ID do usuário vinculado. | `spa-pessoa-por-id` |

As três consultas retornam nome completo, **People (ID da pessoa)**, **ID do usuário** e o link da ficha verificada. People identifica o cadastro da pessoa; o ID do usuário identifica o cadastro de usuário vinculado e é confirmado separadamente. Valores indisponíveis são indicados como não confirmados; ausência de vínculo só é informada quando verificada na interface.

Exemplos no Codex: `$spa-support:spa-pessoa-por-nome` seguido do nome, `$spa-support:spa-pessoa-por-people` seguido do People ou `$spa-support:spa-pessoa-por-id` seguido do ID do usuário. No Claude Code, substitua `$spa-support:` por `/spa-support:`.

### Movimentação e responsável original

| Pedido | Skill |
| --- | --- |
| Mova estas procedures para outro responsável e/ou passo. | `spa-mover-processos` |
| Prepare e salve o script de responsável original destas procedures. | `spa-responsavel-original` |

### Relatórios

| Pedido | Skill |
| --- | --- |
| Revise Origens e proponha substituir atributos redundantes por variáveis de negócio. | `spa-redundancia-atributo` |
| Gere ou atualize um relatório do SPA usando os filtros da consulta. | `spa-relatorio` |

Exemplo no Codex com uma consulta de processos aberta

> `$spa-support:spa-relatorio` Use a consulta aberta no SPA e mantenha os filtros atuais. Gere um relatório dos processos por responsável, com o ID de cada processo, o passo atual e o link para a ficha.

No Claude Code, use `/spa-support:spa-relatorio` com o mesmo pedido. O resultado padrão é um arquivo HTML que abre no navegador e permite filtrar por responsável e exportar as linhas visíveis em CSV. O arquivo é único, segue a identidade visual do SPA e tem o botão Atualizar, que mantém busca, filtros e ordenação ao recarregar os dados.

### Tarefas repetitivas em lote

| Pedido | Skill |
| --- | --- |
| Execute estes scripts para cada linha da planilha. | `spa-lote` |
| Consulte o People de todas as pessoas desta lista. | `spa-lote` |

### Scripts em Novo processo → Ações

| Pedido | Skill |
| --- | --- |
| Preencha este script e mostre as opções para salvar ou executar. | `spa-script` |

Veja o [passo a passo com um script de exemplo](#primeiro-uso-da-spa-script).

Para mudar um ou mais processos de **Em andamento** para **Armazenado**, a skill oferece um modelo SQL para o banco e um modelo Ruby para **Novo processo → Ações**. Informe os IDs internos e o canal desejado. Ambos conferem o lote antes de gravar o status e não registram uma movimentação no histórico.

## Instalar pelo próprio chat

Compartilhe este repositório e peça ao assistente:

> Instale o plugin SPA Support de https://github.com/EvandroSilvaPinto/spa-support-plugin. Leia o README e os manifests, use a instalação nativa adequada ao cliente em que estamos e confira em uma nova sessão se as skills do catálogo estão disponíveis. Não altere o SPA nem habilite permissões amplas. Se faltar acesso a terminal ou instalação de plugins, explique o passo manual necessário.

Em clientes com terminal e instalação de plugins habilitados, o assistente pode executar os comandos abaixo. A instalação respeita as aprovações e políticas do cliente. Um link do GitHub, sozinho, não instala software em qualquer chat nem adiciona o plugin aos catálogos públicos dos fornecedores.

## Claude Code

Na conversa do Claude Code:

```text
/plugin marketplace add EvandroSilvaPinto/spa-support-plugin
/plugin install spa-support@spa-support-marketplace
```

Ou peça ao assistente para executar no terminal:

```sh
claude plugin marketplace add EvandroSilvaPinto/spa-support-plugin
claude plugin install spa-support@spa-support-marketplace --scope user
```

Inicie uma nova sessão e use:

```text
/spa-support:spa-fluxos
```

Para executar as rotinas Python a partir do Claude Code, use o terminal local e prepare o navegador pelo [guia do robô](plugins/spa-support/robo/USO.md).

## Codex

Peça ao assistente para executar no terminal local:

```sh
codex plugin marketplace add EvandroSilvaPinto/spa-support-plugin
codex plugin add spa-support@spa-support-marketplace
```

Inicie uma nova sessão e peça:

```text
Use $spa-support:spa-fluxos para analisar o fluxo aberto no SPA. Primeiro explique os atores, destinatários e regras; não altere nada.
```

Em superfícies sem esses comandos, use o gerenciador de plugins/marketplaces oferecido pelo host. Não há promessa de instalação por URL no ChatGPT comum ou em uma superfície que não permita plugins de repositório. A distribuição usa os formatos oficiais de [plugins OpenAI](https://developers.openai.com/plugins/build/plugins) e [marketplaces Claude Code](https://code.claude.com/docs/en/plugin-marketplaces).

## O que a spa-fluxos cobre

- Explicar, mapear, comparar e diagnosticar configurações de fluxos.
- Preparar e aplicar criação/edição de passos e atributos pelas telas disponíveis.
- Adaptar duplicações, conferindo **executores**, **destinatários** e **associações dos atores** separadamente.
- Revisar regras de habilitação, sequências, próximos passos, fases e condições de falha.
- Examinar dependências de modelos, listas, variáveis, gatilhos, comunicações e recorrências.
- Reabrir objetos após salvar e registrar o que foi confirmado ou permaneceu pendente.

Exemplo de pedido:

> Duplique o passo [código] do fluxo [nome] para o núcleo [destino]. Preserve a origem, confira os atores e recursos do destino e adapte regras, atributos, fases e próximos passos. Antes de criar, confira se já existe um equivalente. Aplique pela interface a configuração definida no pedido.

Não reutiliza atores só pela semelhança dos nomes. Não confunde destinatários da distribuição com quem pode executar a ação. Não exige acesso ao banco para validar o que está visível.

## Alcance e limites

Os controles foram estudados em SPA v84.3.3. O pacote público usa exemplos fictícios e não inclui inventários, configurações reais, consultas SQL, credenciais ou sessões de clientes. Revalide os controles na versão e na conta utilizadas.

Ações no modelador podem persistir imediatamente; a skill diferencia configuração e execução em processo. Uma criação, alteração, ativação ou duplicação real só deve ocorrer no escopo da tarefa solicitada, com as aprovações aplicáveis. Não se testa configuração acionando gatilhos ou processos de produção.

A descoberta não testou salvamento nem profundidade da cópia nativa no SPA. A skill orienta a inspeção da versão atual, reconstrução pela interface quando apropriado e verificação do resultado. Não promete clonagem nativa onde ela não foi observada.

## Estrutura

```text
.agents/plugins/marketplace.json        # catálogo Codex
.claude-plugin/marketplace.json         # catálogo Claude Code
plugins/spa-support/
  plugin.json                          # manifest portable/OpenAI
  .claude-plugin/plugin.json           # manifest Claude Code
  skills/                              # dezesseis skills compartilhadas pelos clientes
  robo/ e spa_robo.py                  # robô Python que executa as rotinas no navegador
examples/support-demo/                 # servidor MCP fictício anterior, opcional
tests/                                # validação do empacotamento público
```

O exemplo MCP não é carregado na instalação do plugin. Ele preserva o código demonstrativo anterior e seus testes, sem adicionar dependências ao uso de spa-fluxos. Veja [o exemplo](examples/support-demo/README.md).

## Verificação e atualização

Para quem mantém o repositório, Node 24.15.x é usado nos testes:

```sh
npm test
claude plugin validate . --strict
claude plugin validate plugins/spa-support --strict
```

Confira os [resultados e limites de compatibilidade](docs/compatibilidade.md). Para uma nova versão, altere a versão nos dois manifests do plugin e na validação. No Claude Code, versões de manifest controlam atualização do cache; não mantenha a mesma versão para uma mudança publicada.

Atualizar no cliente:

```sh
claude plugin marketplace update spa-support-marketplace
claude plugin update spa-support@spa-support-marketplace
```

```sh
codex plugin marketplace upgrade spa-support-marketplace
codex plugin add spa-support@spa-support-marketplace
```

Reabra a sessão após atualizar. Não é necessário alterar manualmente permissões, arquivos de login ou configurações globais para usar a skill.

Licença [MIT](LICENSE). Projeto independente; não é um plugin oficial da Coreplan, OpenAI ou Anthropic.

## Primeiro uso da spa-script

1. Após instalar ou atualizar o plugin, inicie uma nova sessão do assistente. Abra o SPA da procuradoria no navegador conectado e confira o ambiente e a conta.
2. No Codex, copie o pedido abaixo. No Claude Code, troque a primeira linha por `/spa-support:spa-script`.

   ~~~text
   $spa-support:spa-script
   Abra Novo processo → Ações no SPA.
   No campo “Script de”, use a referência “Primeiro teste da equipe”.
   Deixe a data e a hora em branco.
   Preencha o campo “Script” com esta expressão:
   2 + 3
   Mostre as opções disponíveis para salvar ou executar e aguarde minha escolha.
   ~~~

3. Confira se o campo **Script** contém apenas `2 + 3`. A expressão serve para experimentar o preenchimento sem depender de IDs ou cadastros da procuradoria. **Script de**, data e hora são opcionais. Para usar um script da equipe, substitua a expressão pelo texto completo, mantendo as quebras de linha.
4. Leia a lista de opções que o assistente encontrou na tela. Para concluir, responda com o rótulo da opção desejada. Para testar apenas o preenchimento, responda “Pare aqui”. Se escolher salvar ou executar, confira a mensagem que o SPA apresentar.

## Regra de manutenção

Toda alteração neste repositório deve incluir uma atualização deste README no mesmo commit. Mantenha o catálogo de skills, as instruções, os exemplos e a versão coerentes com as alterações aplicáveis. A regra também está registrada em [AGENTS.md](AGENTS.md).
