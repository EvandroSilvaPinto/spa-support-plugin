# SPA Support

Use a skill **spa-fluxos** para explicar e configurar fluxos do SPA Coreplan pela interface do navegador, sem acesso ao banco. Ela cobre passos, atributos, atores, destinatários, fases, regras de transição e dependências.

No Claude Code, invoque `/spa-support:spa-fluxos`. No Codex, use `$spa-support:spa-fluxos`. Defina o fluxo, o passo e o resultado desejado. A skill distingue análise de alteração e confere os valores persistidos depois de salvar.

As skills chamam `spa_robo.py`, executado pelo Python local. Use o [guia do robô](robo/USO.md) para preparar o Chrome e as dependências. O usuário cadastra uma credencial padrão no Windows, e o robô a usa nos endereços autorizados do SPA. O robô também inicia a entrada pelo Google quando a opção aparece e o login padrão está indisponível. A autorização da alteração automatizada é dada pelo usuário na janela local de conferência.

As 15 skills informam qual rotina chamar. O robô fornece os parâmetros, o procedimento e as instruções de intervenção pelo comando orientacao. Cadastre uma URL do SPA com ambiente-salvar para reutilizá-la em futuras sessões.

### Atalho do Chrome no Windows

O SPA Support prepara o atalho **SPA Chrome (Robô)** na Área de Trabalho. No Antigravity, a preparação acontece automaticamente ao abrir o primeiro chat após instalar e habilitar o plugin. Para preparar o atalho imediatamente em uma instalação local, execute `python spa_robo.py instalar` na pasta do plugin.

O atalho abre o Chrome em um perfil exclusivo do robô. Quando esse Chrome está aberto, o robô detecta a conexão local na porta 9222 e mostra **Autorizar** e **Cancelar** em uma aba. Se a conexão não estiver disponível, ele abre o perfil gerenciado. Use `SPA_ROBO_CDP` quando houver um endpoint local configurado separadamente.

O robô abre um perfil persistente próprio do Chrome por padrão. Use `--navegador msedge` para o perfil próprio do Edge ou `--sessao-atual` para conectar o perfil já aberto pelo usuário.

Os exemplos são fictícios. A profundidade da cópia nativa e os efeitos de salvar no SPA não foram testados durante a publicação. O modelador pode persistir ações imediatamente; altere apenas no escopo do pedido.

Código, instalação e compatibilidade: [repositório SPA Support](https://github.com/EvandroSilvaPinto/spa-support-plugin).

No Codex, confira as quinze skills no seletor de skills ($). No Claude Code, procure os comandos com o prefixo /spa-support:. Para testar uma consulta, use $spa-support:spa-fluxo-por-id no Codex ou /spa-support:spa-fluxo-por-id no Claude Code e informe um código FLU conhecido.

As consultas disponíveis são spa-fluxo-por-nome, spa-fluxo-por-id, spa-passo-por-nome e spa-passo-por-id.

## Responsável original

Use `$spa-support:spa-responsavel-original` no Codex ou `/spa-support:spa-responsavel-original` no Claude Code. No SPA, **Salvar executa o script imediatamente**; a skill informa esse efeito na conferência e aguarda confirmação antes de salvar.

## Scripts em Novo processo → Ações

Use `$spa-support:spa-script` no Codex ou `/spa-support:spa-script` no Claude Code. Envie o texto do script e, se desejar, a referência em **Script de**, a data e a hora. Depois de preencher, o assistente apresenta as opções da tela para você escolher como concluir.

## Redundância de atributos em Origens (0.8.0)

No Codex, use `$spa-support:spa-redundancia-atributo`. No Claude Code, use `/spa-support:spa-redundancia-atributo`. A skill consulta Origens, confere a equivalência das variáveis de negócio e sugere substituir referências redundantes. O HTML compacto abre na tabela **Referências por fluxo**, com busca, filtros e exportação CSV.

## Relatórios

No Codex, use `$spa-support:spa-relatorio`. No Claude Code, use `/spa-support:spa-relatorio`. Exemplo de pedido

> Use a consulta aberta no SPA e mantenha os filtros atuais. Gere um relatório dos processos por responsável, com o ID de cada processo, o passo atual e o link para a ficha.

Abra o HTML entregue para pesquisar processos, filtrar por responsável e exportar os resultados visíveis em CSV. O relatório usa a identidade visual do SPA, é um único arquivo com os dados embutidos e tem o botão Atualizar, que recarrega o arquivo regravado pelo Claude mantendo busca, filtros e ordenação.

## Consultas de pessoas — versão 0.6.0

Use `spa-pessoa-por-nome` pelo nome, `spa-pessoa-por-people` pelo People (ID da pessoa) ou `spa-pessoa-por-id` pelo ID do usuário. As três retornam nome, People, ID do usuário vinculado e link da ficha verificada. Os dois identificadores são confirmados separadamente; valores indisponíveis são indicados como não confirmados.

## Consultas e confirmação — versão 0.6.2

Consultas e relatórios em modo de leitura dispensam confirmação, incluindo filtros, paginação e abertura de fichas. Alterações, preenchimento de formulários de alteração, salvamento, movimentações e scripts exigem conferência e confirmação explícita antes da execução.

## Sessão e mesa — versão 0.6.3

Todas as skills informam o usuário conectado e a mesa em uso antes de consultas ou ações e no resultado. A skill `spa-mesa-de` permite entrar como a pessoa solicitada pelo campo The way na sessão atual, com escolha em caso de homônimos e verificação do novo perfil e da mesa.

Use `$spa-support:spa-mesa-de` no Codex ou `/spa-support:spa-mesa-de` no Claude Code, seguido do nome.

## Levantamento de evidência e documento de manutenção

O documento agora registra os IDs do fluxo e do passo e a URL direta da configuração, quando disponíveis. Os prints são identificados como referência do comportamento esperado ou como evidência do defeito. Se só houver um print do cenário esperado, a falha fica descrita à parte, sem ser atribuída à imagem. O registro do chamado fica com o solicitante.

A skill `spa-levantamento-evidencia` confirma na tela do SPA um comportamento indevido, reúne números e valores reais e preenche uma cópia do modelo "Especificação de manutenção" no Google Docs para o dev. Quando o caso puder ter erro em log, consulta o Errbit, pela aba já aberta ou pelo endereço informado pelo usuário, em modo de leitura e registra a URL do erro, ou "Não há". Antes de criar o documento, apresenta o rascunho para confirmação.

Use `$spa-support:spa-levantamento-evidencia` no Codex ou `/spa-support:spa-levantamento-evidencia` no Claude Code, descrevendo o comportamento observado.
