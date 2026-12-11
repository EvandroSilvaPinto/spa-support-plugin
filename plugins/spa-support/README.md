# SPA Support

![versão](https://img.shields.io/badge/vers%C3%A3o-0.10.1-1769e0)
![python](https://img.shields.io/badge/python-3.11%2B-30425e)
![navegador](https://img.shields.io/badge/navegador-Chrome%20%7C%20Edge-1456a0)
![licença](https://img.shields.io/badge/licen%C3%A7a-MIT-0e3263)

Plugin de suporte ao **SPA Coreplan** para Claude Code, Codex e Antigravity. Ele reúne skills de consulta, configuração, scripts, movimentação de processos, relatórios e levantamento de evidências. Todas operam o SPA pela interface do navegador, sem acesso ao banco de dados e sem servidor MCP.

---

## Sumário

- [Como funciona](#como-funciona)
- [Requisitos](#requisitos)
- [Instalação](#instalação)
- [Primeiros passos](#primeiros-passos)
- [Catálogo de skills](#catálogo-de-skills)
- [Tarefas repetitivas em lote](#tarefas-repetitivas-em-lote)
- [Segurança e confirmação](#segurança-e-confirmação)
- [Autenticação e navegador](#autenticação-e-navegador)
- [Relatórios](#relatórios)
- [Levantamento de evidência](#levantamento-de-evidência)
- [Estrutura do plugin](#estrutura-do-plugin)
- [Cobertura e limitações](#cobertura-e-limitações)
- [Histórico de versões](#histórico-de-versões)
- [Licença](#licença)

---

## Como funciona

O trabalho é dividido entre a IA e um robô Python local (`spa_robo.py`):

| Responsável | Faz |
| --- | --- |
| **IA (skill)** | Entende o pedido, escolhe a rotina, monta os parâmetros, apresenta a conferência e relata o resultado. |
| **Robô Python** | Conecta ao navegador, autentica, navega, lê e preenche a tela, repete tarefas em lote, abre a janela de autorização e grava resultados detalhados em arquivo. |

Cada skill é curta e indica apenas qual rotina chamar. O comando `orientacao` devolve os parâmetros, o procedimento e as regras de uso da rotina. Assim, a IA lê só o necessário para cada tarefa.

```text
Pedido do usuário ─▶ Skill ─▶ spa_robo.py orientacao ─▶ spa_robo.py <rotina> ─▶ SPA no navegador
                                                              │
                                                              └─▶ JSON curto com status e resultado
```

## Requisitos

- **Python 3.11** ou posterior.
- **Google Chrome**, ou Microsoft Edge com `--navegador msedge`.
- **Windows** para o cofre de credenciais e o atalho na Área de Trabalho.
- Dependências em [`requirements-robo.txt`](requirements-robo.txt): Playwright e `pywin32-ctypes`.

## Instalação

Na pasta do plugin, que contém `spa_robo.py`:

```powershell
python -m pip install -r requirements-robo.txt
python spa_robo.py capacidades
```

`capacidades` lista as rotinas disponíveis e confirma que o robô está pronto. No Windows, a preparação cria o atalho **SPA Chrome (Robô)** na Área de Trabalho. No Antigravity, ela roda ao abrir o primeiro chat com o plugin habilitado. Em uma instalação local, rode `python spa_robo.py instalar`.

O passo a passo completo de ambiente, login e uso pela IA está no [guia do robô](robo/USO.md).

## Primeiros passos

1. Cadastre o endereço do SPA para reutilizá-lo nas próximas sessões:

   ```powershell
   python spa_robo.py ambiente-salvar --ambiente https://seu-spa.exemplo
   ```

2. Opcionalmente, cadastre a credencial padrão no cofre do Windows:

   ```powershell
   python spa_robo.py credencial-salvar
   ```

3. Teste uma consulta. Use `/spa-support:spa-fluxo-por-id` no Claude Code ou `$spa-support:spa-fluxo-por-id` no Codex e informe um código FLU conhecido.

No Claude Code, as skills aparecem com o prefixo `/spa-support:`. No Codex, aparecem no seletor `$`.

## Catálogo de skills

### Consultas (somente leitura)

| Skill | Finalidade |
| --- | --- |
| `spa-fluxo-por-id` | Nome oficial de um fluxo por ID numérico ou código FLU. |
| `spa-fluxo-por-nome` | ID de um fluxo pelo nome completo ou parcial. |
| `spa-passo-por-id` | Nome de um passo por ID numérico ou código STP. |
| `spa-passo-por-nome` | IDs de passos pelo nome, inclusive dentro de um fluxo. |
| `spa-pessoa-por-id` | Nome e People de uma pessoa pelo ID do usuário. |
| `spa-pessoa-por-nome` | People e ID do usuário pelo nome. |
| `spa-pessoa-por-people` | Nome e ID do usuário pelo People (ID da pessoa). |

As três consultas de pessoa retornam nome, People, ID do usuário vinculado e link da ficha verificada. Os dois identificadores são confirmados separadamente.

### Configuração e operação

| Skill | Finalidade |
| --- | --- |
| `spa-fluxos` | Analisar e configurar fluxos pela interface: passos, atores, distribuição, fases, atributos, regras de transição e dependências. |
| `spa-mesa-de` | Entrar como outra pessoa ou abrir a mesa dela pelo campo **The way**, com escolha em caso de homônimos. |
| `spa-mover-processos` | Mover procedures, alterando responsável e/ou passo e, opcionalmente, **Definitivo** e **Provisório**. |
| `spa-script` | Preparar scripts em **Novo processo → Ações**, ou armazenar processos (Em andamento → Armazenado) via Ruby ou SQL. |
| `spa-responsavel-original` | Preparar e salvar o script de Responsável Original para uma ou mais procedures. No SPA, **Salvar executa o script imediatamente**. |
| `spa-lote` | Repetir qualquer consulta ou alteração para vários itens com um modelo e uma só autorização. |

### Análise e documentação

| Skill | Finalidade |
| --- | --- |
| `spa-relatorio` | Relatório HTML interativo ou pacote BI para o Google Apps Script. |
| `spa-redundancia-atributo` | Consultar Origens dos atributos, indicar variáveis de negócio equivalentes e gerar o HTML **Referências por fluxo**. |
| `spa-levantamento-evidencia` | Confirmar um defeito na tela, reunir evidências e preparar o documento **Especificação de manutenção**. |

## Tarefas repetitivas em lote

Use `spa-lote` quando a mesma rotina precisar rodar para vários itens, como vários scripts, procedures com valores diferentes ou listas de pessoas, passos e fluxos. A IA descreve a tarefa **uma vez** e o robô faz a repetição. Isso reduz o número de chamadas e o volume de texto que a IA precisa ler.

```json
{
  "rotina": "spa-script",
  "modelo": {
    "script": "Procedure.find({{id}}).update!(status: {{status}})",
    "script_de": "Manutenção",
    "conclusao": "Salvar"
  },
  "dados_arquivo": "C:/caminho/ajustes.csv"
}
```

| Parâmetro | Descrição |
| --- | --- |
| `rotina` | Rotina a repetir. Não aceita `spa-mesa-de`, que troca a sessão. |
| `modelo` | Parâmetros da rotina com marcadores `{{coluna}}`. `{{ids\|lista}}` gera uma lista e `{{n\|int}}`, um inteiro. A interpolação Ruby `#{...}` é preservada. |
| `dados` / `dados_arquivo` | Linhas de dados: uma lista JSON, ou um arquivo `.csv` (vírgula, ponto e vírgula ou tabulação) ou `.json`. |
| `itens` | Alternativa ao modelo, com os parâmetros completos de cada item. |
| `campos` | Nas consultas, as chaves de cada resultado devolvidas na saída. |
| `parar_em_erro` | Nas alterações, padrão `true`. Um resultado incerto sempre interrompe o lote. |
| `retomar_de` | Arquivo de resultado de um lote interrompido. Confere e executa só os itens que faltaram. |

**Fluxo de uma alteração em lote**

1. **Conferência.** O robô gera e confere todos os itens sem alterar nada. Retorna `aguardando_confirmacao` com um exemplo e os dados por item, ou `lote_com_pendencias` listando só os itens a corrigir.
2. **Execução.** A IA envia apenas `{"confirmacao": "<token>"}`. O robô relê o lote gravado localmente e abre **uma** janela com todos os itens. Depois de **Autorizar**, executa cada item somente se a tela e a sessão continuarem iguais ao conferido.
3. **Resumo.** A saída traz contagens e apenas os itens com falha. O resultado completo fica em `%LOCALAPPDATA%\SPA Support\lotes`.

No lote, `spa-script` aceita a conclusão **Salvar**, que executa cada script autorizado. Fora do lote, um script livre continua sendo apenas preenchido, e a conclusão fica com o usuário na interface.

## Segurança e confirmação

- **Leitura dispensa confirmação.** Consultas, filtros, paginação, abertura de fichas e relatórios rodam diretamente.
- **Alterações exigem autorização.** Salvar, mover, criar, excluir, ativar ou acionar scripts só acontece depois de uma conferência e de um clique em **Autorizar** na janela do robô. Cancelar, fechar ou deixar passar o prazo de três minutos encerra a tentativa.
- **Conferência na conversa antes de executar.** Todas as skills trazem a regra obrigatória de apresentar ao usuário, na conversa, o resumo do que será alterado (itens, valores atuais e novos, opções marcadas ou em branco) e aguardar a confirmação explícita antes de executar, inclusive quando a ação é feita direto no navegador, sem o robô.
- **Escopo protegido.** A autorização vale para o escopo exibido, numa única execução. Se a sessão, a página ou os valores mudarem, o robô exige nova conferência.
- **Sem repetição às cegas.** Depois de um resultado incerto, o estado é consultado no SPA antes de qualquer nova tentativa.
- **Sessão sempre identificada.** Antes de cada consulta ou ação, e no resultado, a skill informa o usuário conectado e a mesa em uso, separando o perfil conectado da mesa consultada.

## Autenticação e navegador

- Por padrão, o robô abre um **perfil próprio e persistente** do Chrome. Use `--navegador msedge` para o Edge ou `--sessao-atual` para conectar ao perfil já aberto pelo usuário.
- Com o atalho **SPA Chrome (Robô)** aberto, o robô detecta a porta local 9222 e mostra a autorização numa aba do próprio navegador. Use `SPA_ROBO_CDP` ou `--cdp` para um endpoint local configurado à parte.
- A **credencial padrão** fica no Gerenciador de Credenciais do Windows e só é usada nos endereços autorizados com `credencial-autorizar`.
- A **entrada com Google** é iniciada quando a tela oferece essa opção. Escolha de conta, segundo fator e CAPTCHA são concluídos pelo usuário no navegador.

Os comandos `login-padrao`, `credencial-google-salvar` e `credencial-apagar` estão descritos no [guia do robô](robo/USO.md#autenticação).

## Relatórios

`spa-relatorio` gera:

- **HTML local:** um único arquivo com os dados embutidos e a identidade visual do SPA. Tem busca, filtro por coluna, exportação dos resultados visíveis em CSV e o botão **Atualizar**, que recarrega o arquivo regravado mantendo busca, filtros e ordenação.
- **Pacote BI (`.zip`):** `Code.gs`, `BI.html` e `appsscript.json`, para publicar como App da Web no Google Apps Script. Os passos de publicação estão no [guia do robô](robo/USO.md#apresentar-um-relatório-no-google-apps-script).

Exemplo de pedido:

> Use a consulta aberta no SPA e mantenha os filtros atuais. Gere um relatório dos processos por responsável, com o ID de cada processo, o passo atual e o link para a ficha.

## Levantamento de evidência

`spa-levantamento-evidencia` confirma na tela um comportamento indevido e reúne números e valores reais. Em seguida, prepara uma cópia do modelo **Especificação de manutenção** no Google Docs para a equipe de desenvolvimento.

- Registra os IDs do fluxo e do passo e a URL direta da configuração, quando disponíveis.
- Identifica cada print como referência do comportamento esperado ou como evidência do defeito.
- Quando o caso pode ter erro em log, consulta o Errbit em modo de leitura e registra a URL do erro, ou "Não há".
- Apresenta o rascunho para confirmação antes de criar o documento. O registro do chamado fica com o solicitante.

## Estrutura do plugin

```text
spa-support/
├── spa_robo.py                 # ponto de entrada do robô
├── requirements-robo.txt       # dependências Python
├── hooks.json                  # preparação do atalho no início da sessão
├── plugin.json                 # manifesto (também em .claude-plugin/ e .antigravity-plugin/)
├── skills/<skill>/SKILL.md     # uma skill por rotina
└── robo/
    ├── cli.py                  # comandos e orientações
    ├── session.py              # conexão, login e contexto da sessão
    ├── approval.py             # janela de autorização
    ├── queries*.py             # consultas
    ├── changes*.py             # alterações com conferência
    ├── lote.py                 # execução em lote
    ├── report*.py              # relatórios e evidências
    ├── USO.md                  # guia do robô
    └── orientacoes/<rotina>/   # procedimento e referências de cada rotina
```

O comando `orientacao --rotina <rotina>` devolve só as regras essenciais e os parâmetros da rotina pedida. Instalação, endereços, login e cobertura ficam disponíveis com `orientacao --topico <nome>`, e o guia inteiro com `--completo`.

## Cobertura e limitações

- **Fluxos:** a edição reconhece Nome, Descrição, Retorno do passo, Retorno da edição do passo e Passo Ativo. Clonagem, criação de passos e configuração de atores, fases, regras e atributos são feitas pelo usuário, com roteiro da skill.
- **Scripts:** Responsável Original e Armazenar têm conferência específica. O canal SQL entrega o texto para revisão por quem tem acesso autorizado ao banco.
- **Redundância:** a decisão sobre a equivalência de atributos e as mudanças de origem continua com o analista.
- **Validação:** os exemplos são fictícios. A profundidade da cópia nativa e os efeitos de salvar no SPA não foram testados em todas as versões. O modelador pode persistir ações imediatamente, por isso altere apenas no escopo do pedido.

Quando uma operação estiver fora da cobertura, o robô retorna `roteiro_assistido` e a skill entrega um roteiro para execução manual.

## Histórico de versões

| Versão | Mudanças |
| --- | --- |
| **0.10.1** | Regra obrigatória em todas as skills: conferir com o usuário, na conversa, antes de executar qualquer alteração no SPA. |
| 0.10.0 | Nova skill `spa-lote` para tarefas repetitivas, com uma só autorização e resumo curto. `orientacao` passa a devolver apenas o essencial, com `--topico` e `--completo`. |
| 0.9.5 | Robô Python como entrada obrigatória das skills, atalho do Chrome, autorização no navegador e login com Google. |
| 0.8.0 | `spa-redundancia-atributo` com o HTML **Referências por fluxo**. |
| 0.6.3 | Identificação do usuário conectado e da mesa em todas as skills; `spa-mesa-de`. |
| 0.6.2 | Leitura sem confirmação; alterações com conferência obrigatória. |
| 0.6.0 | Consultas de pessoas por nome, People e ID do usuário. |

## Licença

Distribuído sob a licença MIT. Código, instalação e compatibilidade: [repositório SPA Support](https://github.com/EvandroSilvaPinto/spa-support-plugin).
