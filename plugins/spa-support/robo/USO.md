# Robô Python do SPA Support

## Preparar o computador

No PowerShell, a partir da pasta do plugin que contém `spa_robo.py`, instale as dependências no Python local. Use Python 3.11 ou posterior e o Google Chrome instalado no computador.

```powershell
python -m pip install -r requirements-robo.txt
python spa_robo.py capacidades
```

Por padrão, o robô abre o Chrome com um perfil próprio e guarda a sessão nesse perfil entre chamadas. O primeiro acesso pode exigir autenticação no navegador que o robô abrir. Use `--navegador msedge` para abrir um perfil próprio no Edge.

No Windows, a preparação padrão cria o atalho **SPA Chrome (Robô)** na Área de Trabalho. No Antigravity, ela roda no início de um chat com o plugin habilitado. Para preparar o atalho durante uma instalação local, execute `python spa_robo.py instalar`. A preparação reutiliza o atalho existente e usa o ambiente cadastrado quando ele for único. Em uma instalação nova, o atalho abre o SPA PGE-MT.

Ao abrir o Chrome pelo atalho, o robô detecta a porta 9222 nos endereços locais IPv4 e IPv6 e usa o Chrome mesmo que o Edge esteja na outra interface. As confirmações aparecem em uma aba no Chrome. Se o Chrome do atalho estiver fechado, o robô usa o perfil gerenciado. Para um endereço de depuração próprio, configure `SPA_ROBO_CDP` ou passe `--cdp`.

Para usar o perfil já aberto pelo usuário, passe `--sessao-atual`, habilite a depuração em `chrome://inspect/#remote-debugging` ou `edge://inspect/#remote-debugging` e aceite a solicitação de conexão. Se houver um endpoint CDP local separado, informe `--cdp http://127.0.0.1:9222`.

## Endereços do SPA

Quando o robô retornar `url_spa_necessaria`, peça a URL HTTPS do SPA. Se o usuário já tiver fornecido a URL, aproveite o dado. Salve o endereço com `ambiente-salvar --ambiente URL`. Use `ambientes` para listar os endereços guardados. O cadastro de endereços não dá permissão para usar credenciais.

O comando `sessao` reaproveita uma aba compatível. Se não encontrar uma, ele abre uma aba no navegador conectado para o ambiente explícito ou para o único endereço cadastrado. Com mais de um endereço cadastrado, informe `--ambiente`. Use o ambiente retornado por `sessao` na chamada da rotina.

## Autenticação

Use `login-padrao --ambiente URL --login google` para guardar Google como método em um SPA específico. O comando aceita também `senha` e `manual`. Para consultar a configuração, use `login-padrao --ambiente URL`. Uma opção `--login` passada diretamente a `sessao` vale para aquela chamada.

Use `login-padrao --ambiente URL --login google_auto` para selecionar automaticamente a conta disponível que corresponda ao e-mail cadastrado no cofre do Windows para esse SPA. Se a conta Google usa outro e-mail, acrescente `--conta-google EMAIL`. A seleção exige uma única opção correspondente na tela oficial do Google aberta a partir do SPA.

Use `credencial-google-salvar --ambiente URL` para cadastrar a senha da conta Google configurada. A janela local grava essa senha no cofre do Windows em um registro próprio para a conta. O robô preenche a senha apenas na página oficial de senha do Google e quando a conta exibida corresponde ao e-mail configurado. Consentimento, segundo fator ou outras verificações são concluídos no navegador.

**Login padrão em todos os ambientes.** Execute `credencial-salvar` e preencha usuário, senha e os endereços HTTPS autorizados na janela local. O Gerenciador de Credenciais do Windows guarda a credencial padrão. Quando precisar entrar, o robô usa o mesmo cadastro em cada formulário compatível de um endereço autorizado. A regra vale para Mato Grosso e para as demais regiões.

**Google e entrada manual.** O robô sempre reutiliza uma sessão ativa. Quando a tela oferece **Entrar com Google** e não há formulário reconhecido ou credencial autorizada para o SPA, ele inicia essa entrada. Se o perfil voltar autenticado ao SPA, a rotina continua. O estado `login_google` aponta para uma etapa que precisa de atenção no navegador, como escolha de conta, senha ou segundo fator. Use `--login google` para escolher o Google em um ambiente que oferece os dois métodos, ou `--login manual` para entrar pessoalmente. A senha cadastrada para o SPA é preenchida apenas no formulário da origem autorizada. [Documentação da entrada com Google](https://developers.google.com/identity/gsi/web/guides/personalized-button)

Para autorizar um endereço novo, use `credencial-autorizar` e confirme o endereço na janela. O robô reaproveita a credencial já cadastrada. `credencial-apagar` remove a credencial padrão e, com `--ambiente`, remove o acesso automático naquele endereço. Cadastros por ambiente de versões anteriores continuam válidos para o endereço cadastrado.

```powershell
python spa_robo.py credencial-salvar
python spa_robo.py credencial-autorizar --ambiente https://spa.exemplo.test
python spa_robo.py credencial-apagar --ambiente https://spa.exemplo.test
```

Se aparecer CAPTCHA, segundo fator, login externo ou um formulário que o robô não reconheça, termine a autenticação no navegador. Após uma recusa ou resposta indeterminada, confira a tela antes de tentar outro login.

## Chamadas da IA

O terminal local e `spa_robo.py` são a entrada obrigatória das skills para operar o navegador. Resolva `spa_robo.py` na raiz da cópia instalada, dois níveis acima da pasta da skill. Execute `sessao` como primeira ação de acesso ao SPA e informe a conta, a mesa e o ambiente retornados. Quando o robô indicar ambiguidade, selecione pelo parâmetro `--aba` com a URL exata fornecida pelo usuário. Preserve o ambiente entre a conferência e a execução. Se o robô não reconhecer a conta, informe o impedimento. As variáveis `SPA_ROBO_USUARIO_SELETOR`, `SPA_ROBO_MESA_SELETOR` e `SPA_ROBO_ORGAO_SELETOR` aceitam seletores conhecidos e documentados pela instalação. Use o mesmo seletor em todas as etapas.

```powershell
python spa_robo.py sessao
'{"valor":"FLU42"}' | python spa_robo.py spa-fluxo-por-id --usuario 'Nome completo exibido' --params -
```

Passe os parâmetros como objeto JSON em arquivo UTF-8 ou na entrada padrão (`--params -`). Cada chamada retorna um objeto JSON na saída padrão. `status` indica o resultado ou a ação necessária. Quando voltar uma conferência, mostre ao solicitante os dados e o efeito observado. Passar o campo `confirmacao` com os mesmos dados abre a janela local. A alteração só prossegue quando o usuário clicar em **Autorizar**. Cancelar, fechar ou deixar o prazo de três minutos expirar encerra a tentativa. Em caso de resultado indeterminado após uma alteração, consulte pelo robô o estado antes de repetir.

Uma rotina pode retornar opções, indicar cobertura parcial ou depender de controles específicos da versão do SPA. Quando o robô pedir login, autorização de conexão ou outra intervenção, indique a etapa manual ao usuário e retome pelo mesmo executável após ele concluí-la. Quando um comando indicar que a operação está fora da cobertura, entregue um roteiro para o usuário. A IA deve usar exclusivamente o robô para operar o navegador. A sessão de navegador do ChatGPT e o controle de computador não fazem parte da execução dessas skills.

## Identificação da sessão e da mesa

Antes de executar cada consulta ou ação no SPA, obtenha do comando `sessao` o usuário conectado e a mesa em uso e informe explicitamente ao usuário: **Usuário conectado: {nome completo}; mesa em uso: {nome da pessoa ou mesa exibida}.** Essa identificação é informativa e não exige confirmação adicional.

Diferencie o perfil conectado da mesa selecionada: consultar a mesa de outra pessoa não significa estar conectado como ela. Se estiver fora da mesa de trabalho e não houver mesa selecionada visível, informe **mesa: não exibida nesta página**. Se não conseguir confirmar o usuário, informe **usuário conectado: não confirmado** e identifique a sessão antes de executar a consulta ou ação solicitada. Não presuma a identidade a partir do nome pesquisado, do destinatário da ação ou de uma sessão anterior.

Ao trocar de usuário ou mesa, informe o contexto de origem antes da troca e confirme explicitamente o novo usuário e a nova mesa após a mudança. Inclua também o contexto confirmado na resposta de resultado ou na conferência da ação.

## Consultas e confirmação de alterações

Execute consultas, buscas, diagnóstico, comparação e relatórios em modo de leitura sem pedir confirmação. Isso inclui preencher filtros de pesquisa, paginar e abrir fichas para conferir os dados. Obtenha órgão e ambiente da sessão existente. Peça esclarecimento somente quando faltar um dado necessário ou houver ambiguidade que afete o resultado.

Para demandas que preencham formulários de alteração, salvem, movam, criem, dupliquem, excluam, ativem ou acionem scripts no SPA, prepare a conferência antes dessas ações. A leitura e as pesquisas necessárias para preparar a conferência podem ser feitas diretamente. Apresente ação e resultado esperado; ambiente observado; nomes, códigos e IDs; lote e quantidade; origem e destino; valores atuais → propostos; campos opcionais e opção de conclusão; efeitos conhecidos e dados não confirmados, conforme aplicável. Para pessoas, diferencie People (ID da pessoa) de ID do usuário.

Na mensagem que acompanha a janela, informe a ação concreta, o usuário conectado, o destino e o efeito esperado. Para trocar de usuário, por exemplo, indique o perfil atual e o perfil que será aberto e peça que a pessoa clique em **Autorizar** na janela do robô. A janela mostra a sessão, os detalhes da operação e os valores atuais e propostos quando aplicável. Uma autorização cobre o escopo exibido. Se o escopo mudar, apresente uma nova conferência.

Após a confirmação, execute somente o escopo conferido e verifique o resultado. Em resultado incerto, consulte o estado antes de repetir para evitar duplicidade. Esta regra prevalece sobre orientações operacionais de execução imediata nas referências. Uma consulta não autoriza alterar cadastros nem executar scripts, mesmo quando o script se destina a obter informações.

## Parâmetros por rotina

| Rotina | Entrada principal |
| --- | --- |
| `spa-fluxo-por-id`, `spa-fluxo-por-nome` | `valor` com ID/código FLU ou nome. |
| `spa-passo-por-id`, `spa-passo-por-nome` | `valor` com ID/código STP ou nome. Informe `fluxo` quando conhecido. |
| `spa-pessoa-por-id`, `spa-pessoa-por-nome`, `spa-pessoa-por-people` | `valor` com ID do usuário, nome ou People. |
| `spa-mesa-de` | `nome`, `nome_exato` para resolver ambiguidade, `somente_preencher` quando solicitado. Use `entrar_como: true` quando o pedido for trocar o usuário conectado. |
| `spa-mover-processos` | `procedure_ids`, `responsavel` e/ou `passo`, `definitivo` e `provisorio` opcionais. |
| `spa-responsavel-original` | `people`, `procedure_ids`, `data` e `hora` opcionais. |
| `spa-script` | `script`, `script_de`, `data`, `hora`, `conclusao` ou `operacao: armazenar`, `canal` e `procedure_ids`. |
| `spa-fluxos` | `codigo` do fluxo, `passo` quando aplicável. Para ler, use `operacao: consultar` e `secao: dados` ou `atributos` se precisar de uma seção do passo. Para editar, use `operacao: editar-passo` com `campos`. |
| `spa-relatorio` | `output` em `.zip` para o BI do Google Apps Script ou `.html` para abrir localmente. Informe `title`, `headers` e `rows` para dados já coletados, `sections` para texto, ou `table_selector` na aba atual. Se precisar, informe `next_selector`, `total_selector` e `id_column` após observar os controles. |

| `spa-redundancia-atributo` | `targets` para coletar ou `records` (sete campos do procedimento da rotina) e `output` para o HTML. |
| `spa-lote` | `rotina`, `modelo` + `dados`/`dados_arquivo` ou `itens`; depois `confirmacao`. Veja **Lotes e tarefas repetitivas**. |
| `spa-levantamento-evidencia` | `title`, `symptom`, `expected`, `targets` com os controles a registrar e `screenshot` ou `output` quando necessário. Para o Errbit, use `check_errbit`, `errbit_url` ou `errbit_targets` com os controles observados numa aba já aberta. |

## Lotes e tarefas repetitivas

Quando a mesma rotina precisar rodar para dois ou mais itens (vários scripts, várias procedures, várias pessoas ou passos), não chame a rotina item a item: monte **um** JSON para `spa-lote` e deixe o robô repetir o trabalho. A IA descreve a tarefa uma vez; o robô gera os itens, confere tudo na mesma sessão do navegador e devolve só um resumo.

- `rotina`: a rotina a repetir (consulta ou alteração; `spa-mesa-de` não é aceita).
- `modelo`: os parâmetros da rotina com marcadores `{{coluna}}`. Um marcador sozinho preserva o tipo do valor; `{{ids|lista}}` transforma `"1, 2 3"` em lista e `{{n|int}}` em inteiro.
- `dados`: lista de objetos com as colunas, ou `dados_arquivo` com o caminho de um `.csv` (vírgula, ponto e vírgula ou tabulação) ou `.json`. Prefira apontar o arquivo do usuário a copiar os dados para o JSON.
- `itens`: alternativa ao modelo, com os parâmetros completos de cada item.
- `campos` (consultas): chaves de cada resultado a devolver na saída; o resultado completo fica no arquivo indicado em `arquivo`.
- `parar_em_erro` (alterações): padrão `true`. Resultado incerto sempre interrompe o lote.

**Consultas** executam direto e retornam `lote_consultado`. **Alterações** têm duas chamadas: a primeira confere todos os itens sem alterar nada e retorna `aguardando_confirmacao` com um exemplo do item 1 e os dados por item (ou `lote_com_pendencias`, listando só os itens a corrigir). Apresente essa conferência ao usuário e chame de novo apenas com `{"confirmacao": "<token>"}`: o robô relê o lote gravado localmente, abre **uma** janela com todos os itens e, após **Autorizar**, executa cada item somente se o escopo na tela continuar igual ao conferido. No lote, `spa-script` aceita `conclusao: "Salvar"`, que executa cada script autorizado.

A saída final traz contagens, só os itens com falha e `arquivo` com o resultado completo. Se o lote parar, use `{"retomar_de": "<arquivo>"}` para conferir e executar apenas os itens não executados.

```powershell
'{"rotina":"spa-script","modelo":{"script":"Procedure.find({{id}}).update!(status: {{status}})","script_de":"Manutenção","conclusao":"Salvar"},"dados_arquivo":"C:/dados/ajustes.csv"}' | python spa_robo.py spa-lote --usuario 'Nome completo exibido' --params -
'{"confirmacao":"<token devolvido>"}' | python spa_robo.py spa-lote --usuario 'Nome completo exibido' --params -
```

## Cobertura desta versão

- **Fluxos.** A consulta inventaria o que está visível. A edição reconhece Nome, Descrição, Retorno do passo, Retorno da edição do passo e Passo Ativo. Clonagem, criação de passos e configuração de atores, fases, regras e atributos são operações manuais do usuário nesta versão.
- **Scripts.** Os modelos de Responsável Original e de Armazenar têm fluxo de conferência específico. Um texto de script fornecido é conferido e preenchido no editor identificado. Seu envio é concluído na interface. O canal SQL entrega o texto para revisão por quem tem acesso autorizado ao banco.
- **Redundância.** O robô coleta os campos indicados e gera o HTML. A equivalência entre atributo e variável de negócio, a decisão sobre origens e suas mudanças continuam sujeitas à análise da equivalência.
- **Evidências.** O robô lê os controles indicados, registra evidências, prepara o rascunho e pode observar o Errbit aberto, se solicitado. O usuário decide o vínculo com o erro e pode criar e preencher a cópia no Google Docs a partir do rascunho.

## Apresentar um relatório no Google Apps Script

1. Gere o relatório com `output` terminado em `.zip` e extraia o pacote.
2. Abra um projeto no [Google Apps Script](https://script.google.com/). Copie `Code.gs` para o arquivo de código do projeto e crie um arquivo HTML chamado `BI` com o conteúdo de `BI.html`. Nas configurações do projeto, habilite a exibição do manifesto e copie `appsscript.json` para o manifesto de um projeto criado para o painel.
3. Em **Implantar → Nova implantação → App da Web**, confira quem terá acesso e implante. Abra o endereço fornecido pelo Apps Script. O manifesto inicial restringe o acesso ao proprietário.
4. Depois de uma nova coleta, substitua o conteúdo de `BI` pelo arquivo do novo pacote e atualize a implantação com uma nova versão. O botão **Atualizar** recarrega a coleta publicada.

O pacote contém os registros do relatório. Use o projeto e o acesso correspondentes ao público autorizado para consultar esses dados.
