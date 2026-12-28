# API do SPA Coreplan

API REST local para consultar processos, fluxos, passos e pessoas do SPA da PGE-MT. Use Node.js 24.15 ou posterior da linha 24, ou Node.js 26 em diante. O modo ao vivo usa a sessão de um perfil dedicado do Chrome.

A versão 0.5.1 usa jsdom para ler o HTML do SPA, mantendo a execução de scripts das páginas desativada. Rode `npm audit` na pasta da API para consultar os alertas das dependências instaladas.

Na versão 0.5.2, as leituras usam uma fila compartilhada com até duas consultas simultâneas ao SPA. Coletas por ID também leem dois registros por vez. Buscas globais simultâneas de passos compartilham o carregamento do catálogo e do índice. Origens, leitura da grade e movimentação usam outra fila que abre no máximo uma aba automatizada extra por vez. A aba de login continua disponível para o operador, e a execução de uma movimentação exige confirmação explícita.

O servidor responde com HTTP `429` e `fila_spa_ocupada` se o limite de espera for atingido, ou `fila_spa_expirada` se a tarefa esperar mais de 4 segundos na fila de leitura ou 15 segundos na fila de abas. Uma tarefa que expira ainda na fila é descartada. Consulte a situação retornada antes de tentar qualquer movimentação novamente.

## Consultar o SPA da PGE-MT

Com o Chrome instalado, execute os comandos abaixo na pasta do projeto. O token autentica quem chama a API local. O login do SPA é feito na janela do Chrome que abrir.

```powershell
npm ci
$env:SPA_API_TOKEN = Read-Host 'Defina um token aleatório com ao menos 32 caracteres' -MaskInput
node src/servidor.mjs --spa
```

Depois de entrar no SPA, faça a consulta em outro terminal. Use o mesmo valor de token nos dois terminais.

```powershell
$token = Read-Host 'Valor de SPA_API_TOKEN' -MaskInput
$numero = Read-Host 'Número do processo'
$url = 'http://127.0.0.1:8787/v1/processos?numero=' + [uri]::EscapeDataString($numero)
Invoke-RestMethod $url -Headers @{ Authorization = "Bearer $token" } | ConvertTo-Json
```

Para abrir uma procedure específica, use `GET /v1/processos?id=<ID>` com o mesmo cabeçalho e substitua `<ID>` pelo ID interno da ficha. Envie um único parâmetro, `numero` ou `id`. O retorno inclui o ID, o link da ficha e o número judicial quando disponível. Uma busca por número judicial retorna a ficha que o SPA apresenta para esse número.

`401` indica que falta autenticação na API local, `403` indica que o SPA recusou a consulta, `409` indica múltiplas fichas encontradas com o mesmo número e `503` indica que é necessário entrar no SPA. O processo usa o perfil `%LOCALAPPDATA%\ApiSpa\Chrome`. Para escolher outro diretório dedicado, defina `SPA_PERFIL_CHROME`. Fechar a janela do Chrome encerra o servidor.

A rota foi observada no navegador e confirmada com o analisador HAR do [Reverse API Engineer](https://github.com/kalil0321/reverse-api-engineer). A busca usa `GET /procedures/search` com os parâmetros `utf8`, `gq` e `credits_edited_data` e retorna HTML. O conector reaproveita o contexto autenticado do Chrome e responde com JSON.

## Executar a demonstração

Na pasta do projeto, inicie o servidor.

```powershell
node src/servidor.mjs --demo
```

Em outro terminal, consulte o processo fictício.

```powershell
Invoke-RestMethod 'http://127.0.0.1:8787/v1/processos?numero=DEMO-001%2F2026' |
    ConvertTo-Json
```

| Rota | Resposta |
| --- | --- |
| `GET /health` | Status do servidor e fonte dos dados |
| `GET /v1/processos?numero=...` | Processo encontrado e fonte dos dados |
| `GET /v1/processos?id=...` | Ficha do ID informado no modo ao vivo |

A fonte é `spa`, `demonstracao` ou `arquivo_local`. A consulta retorna `400` para um número ausente, duplicado na consulta ou inválido, `404` quando o processo não é encontrado e `405` para métodos diferentes de GET nas rotas listadas. `GET /health` informa se o servidor local está respondendo.

## Consultar cadastros

As rotas abaixo usam o mesmo cabeçalho de autenticação local no modo `--spa`.

| Rota | Filtros |
| --- | --- |
| `GET /v1/fluxos` | `id`, `codigo` FLU ou `nome` |
| `GET /v1/passos` | `id`, `codigo` STP ou `nome`, com `fluxo_id` opcional |
| `GET /v1/pessoas` | `people`, `nome` ou `usuario_id` |

O JSON contém `itens`, `fonte` e `mais` quando há resultados adicionais. Cada resposta traz no máximo seis fichas. As fichas de fluxo e passo contêm ID, código, nome e link. O passo inclui o ID do fluxo. O ID interno vem do link da ficha e o código STP vem do cadastro. A busca global monta um índice em memória dos fluxos visíveis, repete leituras que sofrerem falhas temporárias e confere as fichas antes de retorná-las. A primeira busca pode demorar enquanto o índice é preparado. Se parte do catálogo estiver inacessível ou mudar durante a consulta, o JSON sinaliza `parcial: true`.

Para pessoas, a resposta inclui People, nome, link e o ID do usuário quando o vínculo está visível. A busca por ID de usuário resolve o nome no seletor que a sessão pode ler e confirma o ID vinculado na ficha do RH. Um `422` com `usuario_nao_confirmado` indica que o vínculo ficou sem confirmação.

## Consultas operacionais

Estas rotas de leitura exigem a sessão do SPA e o token local.

| Rota | Filtros e resultado |
| --- | --- |
| `GET /v1/fluxos/inventario` | `id` do fluxo, `secao` (`passos`, `atores`, `variaveis`, `atributos` ou `origens`) e `pagina` a partir de 1. Em `atributos`, inclua `passo_id`. Em `origens`, inclua `variavel_id` para ler as referências selecionadas. |
| `GET /v1/sessao` | `tipo=mesa` ou `tipo=usuario`, com filtro por `id` ou `nome`. Para usuário, o filtro é obrigatório. A mesa é a da abertura padrão de /workspace. |
| `POST /v1/processos/coleta` | Envie até 20 IDs distintos em `ids` e uma lista `campos`. A resposta inclui apenas os campos solicitados e as pendências. |

Corpo da coleta com ID ilustrativo: `{"ids":["123"],"campos":["numero","passo","responsavel_atual"]}`. Outros campos aceitos incluem `numero_spa`, `url`, `status`, `fase`, `data_distribuicao` e `responsavel_original`. Um valor `null` indica que o campo ficou sem confirmação. A API usa o rótulo explícito para verificar o responsável original. O inventário traz até 20 itens e indica `proxima` quando houver mais páginas. Em Origens, o resultado com `referencias_confirmadas: true` corresponde às opções selecionadas naquele editor.

## Movimentar processos após confirmação

No modo `--spa`, as duas rotas exigem o token local e JSON no corpo.

| Rota | Corpo |
| --- | --- |
| `POST /v1/movimentacoes/previa` | `procedure_ids` como lista de IDs internos em texto e `responsavel_id` e/ou `passo_id`. `definitivo` e `provisorio` são booleanos opcionais. |
| `POST /v1/movimentacoes/executar` | `confirmacao` recebida na prévia e `autorizado: true`, após aprovação da conferência. |

A prévia lê a tela nativa e devolve conta, situação atual, destino, opções e um identificador de uso único que vence em dez minutos. A execução revalida a conferência e a seleção antes de acionar **Mover** uma vez. A resposta lista IDs verificados e pendentes. Se houver pendências ou resultado incerto, confira as fichas antes de qualquer nova tentativa.

A API abre a tela **Mover processos** no SPA da PGE-MT. A configuração `SPA_MOVIMENTACAO_URL` pode indicar outro endereço já conferido da mesma instalação. A API exige que a grade dê para conferir integralmente, com até 100 IDs no pedido. Se a paginação ou as opções não deixarem conferir a seleção, conclua pela interface autorizada.

Execute `npm test` para verificar a movimentação em um SPA simulado no Chrome.

## Usar um arquivo local

Se você já possui uma exportação autorizada, prepare um JSON no formato de [processos.demo.json](processos.demo.json). Mantenha um `numero` textual e único por registro. Os campos `situacao`, `fluxo` e `passo` são opcionais. A busca faz correspondência exata e preserva zeros à esquerda, letras e separadores.

```powershell
$env:SPA_PROCESSOS_JSON = 'C:\dados\processos.json'
node src/servidor.mjs
```

O catálogo é carregado na inicialização. Reinicie o servidor para ler alterações do arquivo. Use `SPA_PORTA` para trocar a porta. A API escuta em `127.0.0.1` e usa o acesso local à máquina como limite de acesso.
