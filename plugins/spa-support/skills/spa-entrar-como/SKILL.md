---
name: spa-entrar-como
description: Use quando pedirem para entrar, logar ou acessar o SPA com ou como outro usuário (por exemplo, "entre com o usuário João", "entrar como Maria").
---

Use [sessao usuario](../../references/api-operacao.md) para localizar opções pelo ID ou nome. Confira conta e alvo na aba em que a troca será feita. Use o seletor nativo para aplicar a troca só depois da confirmação.

Entre com o usuário pedido pela página **Do you know the way?** (`/do_you_know_the_way`). Se o pedido for a mesa ou a caixa de alguém, use [spa-mesa-de](../spa-mesa-de/SKILL.md), que mantém o usuário conectado.

1. Na aba autenticada do SPA, confira ambiente, conta e mesa conforme [contexto e conferência](../../references/operacao.md). Anote a conta original.
2. Abra `/do_you_know_the_way` no mesmo domínio dessa aba. Aguarde a página terminar de carregar e leia-a de novo antes de concluir que houve redirecionamento.
3. Abra o seletor pesquisável **The way** e procure o nome. Com mais de uma pessoa compatível, liste os nomes completos e pergunte qual é. Sem resultado, peça um nome mais completo.
4. Mostre ambiente e conta atual → usuário escolhido e aguarde **confirmação explícita**. Só então selecione a pessoa e clique em **Gimme the way**.
5. Confira o retorno ao SPA: mensagem **You know the way!**, nome completo no menu da conta e mesa aberta. A saudação sozinha não distingue homônimos. Informe o que cada indicação mostra; se o menu ainda exibir a conta original, diga isso.

A troca não autoriza alterar processos: o que for gravado depois pode ficar em nome desse usuário, então repita a conferência com a conta ativa. Ao terminar, avise qual conta ficou ativa e ofereça voltar à original.

Se a página não abrir, redirecionar de fato ou não oferecer a pessoa, informe o impedimento. Não envie o formulário por script, não tente outros endereços e não peça a senha da pessoa. Se aparecer a tela de login, o usuário faz o login.
