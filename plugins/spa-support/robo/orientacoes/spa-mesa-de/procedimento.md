# SPA — Mesa de um usuário

Na página `/workspace`, quando o seletor **Minha mesa** oferece a mesa desejada, o robô usa esse controle e confirma o nome selecionado e o usuário conectado. Essa opção troca a mesa em exibição. A rotina abaixo é usada nas versões da interface sem esse seletor.

Para um pedido explícito de **entrar como** alguém, passe `entrar_como: true` para usar **The way**. Confira o nome do usuário conectado após o retorno para o SPA.

Acessar a mesa da pessoa solicitada usando a interface do SPA no navegador atual.

## Fluxo

1. Usar o comando `sessao` do robô para reconhecer a aba atual do SPA e o usuário conectado.
2. Acessar `/do_you_know_the_way` no mesmo domínio da sessão autenticada. Se a aba já estiver nessa página, inspecioná-la sem recarregar.
3. Abrir o seletor **The way \***, pesquisar pelo nome solicitado e ler as opções retornadas.
4. Se houver mais de uma pessoa compatível, pedir uma escolha curta com os nomes completos e manter a página pronta para continuar. Incorporar respostas como “exemplo” à busca anterior. Não escolher arbitrariamente nem fixar João Exemplo como padrão.
5. Apresentar a pessoa que o robô identificou. Usar o retorno da conferência para solicitar a autorização do usuário na janela do robô, inclusive se o pedido se limitar ao preenchimento do campo.
6. Confirmar que a mesa abriu e que o perfil corresponde à pessoa selecionada. Os sinais observados incluem a página `/workspace`, a saudação **Olá, JOÃO.**, o nome completo no menu e a mensagem **You know the way!**. A saudação sozinha não distingue homônimos.
7. Manter a aba aberta e responder brevemente com o nome da pessoa cuja mesa foi acessada.

## Situações observadas

- Uma sessão de navegador diferente pode redirecionar para `/users/sign_in`, exibindo apenas Google e token. Verificar se foi usada a aba atual autenticada antes de concluir que não existe o campo The way. Se a aba correta também exigir autenticação, explicar o bloqueio e solicitar que o usuário faça login; não iniciar outro método de acesso por conta própria.
- O seletor é pesquisável (Select2). Se o robô não reconhecer o seletor, informe ao usuário o impedimento.
- IDs de elementos e identificadores de abas variam. Obter estado atualizado ao retomar uma escolha ou após erro de elemento obsoleto.
- Se não houver correspondência, informar o resultado e pedir um nome mais completo. Encerrar ao confirmar a mesa; não alterar processos nem outras configurações.

Exemplo: “entre na mesa de joão” pode retornar **JOÃO EXEMPLO**, **JOÃO MODELO** e **JOÃO DEMONSTRAÇÃO**. Perguntar qual deles; com a resposta “exemplo”, selecionar **JOÃO EXEMPLO**, entrar e verificar o perfil.
