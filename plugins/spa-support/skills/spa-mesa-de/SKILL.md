---
name: spa-mesa-de
description: Use quando pedirem para abrir, acessar ou entrar na mesa ou na caixa de outra pessoa no SPA, voltar para a própria mesa ou verificar qual mesa está ativa.
---

Use [sessao mesa](../../references/api-operacao.md) para ler as opções e encontrar a mesa por nome ou ID. Confira a mesa efetivamente aberta e a correspondência da conta na aba que será usada antes de solicitar a confirmação.

Troque a mesa pelo **seletor de mesa/caixa do próprio usuário conectado**. A conta continua a mesma. "Entre na mesa de João" e "abra a caixa de João" são pedidos de mesa. Se o pedido for entrar com ou como o usuário, use [spa-entrar-como](../spa-entrar-como/SKILL.md).

1. Na aba autenticada do SPA, confira ambiente, conta e mesa conforme [contexto e conferência](../../references/operacao.md).
2. Abra a Mesa de Trabalho (`/workspace`) e localize no topo o seletor que mostra a mesa atual, normalmente **Minha mesa**.
3. Abra o seletor e procure a pessoa. Com mais de uma opção compatível, liste os nomes completos e pergunte qual é.
4. Mostre a mesa atual → mesa escolhida, com a conta mantida, e aguarde **confirmação explícita** antes de selecionar.
5. Confira de novo: o seletor mostra a mesa escolhida e a conta conectada não mudou. Informe as duas. Para voltar, selecione **Minha mesa** no mesmo seletor.

Se o seletor não existir ou não listar a pessoa, a conta não tem acesso a essa mesa por ele. Informe isso e pergunte se o usuário quer entrar como a pessoa. Não abra `/do_you_know_the_way` sem esse pedido. Não altere processos.
