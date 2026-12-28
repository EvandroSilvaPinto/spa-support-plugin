# Consulta de processos pela API

A API local do SPA da PGE-MT valida a consulta com a sessão do perfil dedicado do Chrome. Use-a para localizar pela procedure interna ou pelo número judicial. Para homologação, outra instalação ou quando a tarefa exigir conferência de conta ou mesa, use o contexto do navegador do host.

Com o servidor iniciado no modo `--spa` e uma sessão autenticada, execute o cliente do plugin com Node.js.

```sh
node "<raiz-do-plugin>/tools/consultar-processo.mjs" --id "12345"
node "<raiz-do-plugin>/tools/consultar-processo.mjs" --numero "0000000-00.2000.0.00.0000"
```

O cliente lê o mesmo token do servidor da variável `SPA_API_TOKEN`, de um arquivo apontado por `SPA_API_TOKEN_FILE` ou de `%LOCALAPPDATA%/ApiSpa/token.local` no Windows, nessa ordem. Para trocar a porta padrão 8787, use `SPA_PORTA`. O cliente chama apenas `127.0.0.1`. Mantenha o token fora do chat, dos comandos digitados e do repositório.

Em caso de sucesso, use o ID interno, o número judicial quando disponível e o link da ficha. Faça a busca por ID quando o usuário indicar uma procedure específica. A busca pelo número judicial pode apontar para outra ficha relacionada. A API não fornece passo atual, responsável, prazo, mesa ou status da movimentação. Confira esses dados na interface antes de usá-los.

- `api_local_indisponivel` ou `token_nao_configurado` indica que a consulta pode seguir pela interface autenticada, se disponível.
- `sessao_spa_necessaria` indica que é preciso autenticar o perfil dedicado ou usar a sessão autorizada do host.
- `processo_nao_encontrado`, `consulta_nao_autorizada` e `multiplos_processos` precisam ser tratados de acordo com o retorno. Peça o ID interno quando houver mais de uma ficha por número.
