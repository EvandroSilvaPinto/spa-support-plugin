# Modelo "Especificação de manutenção": o que preencher

Estrutura da cópia, na ordem do modelo. Preencha somente os valores; mantenha títulos e instruções.

## Identificação do projeto

- **Cliente:** nome do cliente (por exemplo, PGE-MT).
- **Imagem:** print inserido no campo, ou indicação de onde anexar a evidência. Identifique se mostra o comportamento esperado ou a falha. Se houver apenas o print do esperado, mantenha-o como referência e descreva o erro em texto, marcando-o como relatado se não foi verificado. Se houver seta, identifique exatamente o componente indicado e onde fica na tela.
- **Solicitante (interno):** quem abriu a demanda e a área (por exemplo, Implantação).

## Problemática da solicitação

Parágrafos curtos, nesta ordem (tamanho de fonte 12 no corpo da problemática, 11 no restante, como nas demandas anteriores):

1. **Sintoma** em uma ou duas frases.
2. **Cenário observado:** mesa/usuário, fluxo (nome e ID), passo (nome e ID; código STP se confirmado), filtros, agrupamento, ordenação, quantidade de resultados.
3. **Resultado esperado.**
4. **Resultado obtido:** diferencie o que foi observado do que foi relatado. Ao comparar execução individual e em massa, diga em qual modo ocorre a falha e distinga a ausência do componente de uma falha de carregamento no componente. Use valores reais quando disponíveis.
5. **Padrão observado:** o que explica os casos.
6. **Causa provável:** marcada como hipótese, com a observação de que o código não foi analisado.

## Requisitos funcionais (RF001, RF002...)

Frases no imperativo/"deve", testáveis, uma por requisito: o comportamento correto, as exceções (formatos, vazios) e a persistência após recarregar ou paginar.

## Regras de negócio (RN001, RN002...)

Contexto de uso: por que o usuário depende do comportamento correto e o que **não** deve mudar (por exemplo, exibição ou paginação).

## Links das telas

Um item por link, com a descrição da relação direta com o problema e a indicação de qual mesa/usuário abre a tela. Inclua a URL direta da configuração do passo, quando disponível, e separe-a do caminho usado para reproduzir o erro. Marque links inferidos e ainda não testados como não verificados.

## Link do Errbit

Registre a URL e a relação com o problema. Se a consulta não ocorreu, use "Não consultado"; se ocorreu sem resultado pertinente, informe o escopo e o período consultados.

## Dicas para preencher no Google Docs

- Copie o modelo e renomeie para algo relacionado ao erro (por exemplo, "Manutenção SPA - {resumo do defeito}"). Não edite o modelo.
- O texto do Docs é desenhado em canvas: confira por capturas de tela. Para substituir um parágrafo, selecione com triplo clique, ou com Ctrl+Shift+Seta para cima em vários, e digite por cima.
- Ao digitar sobre um parágrafo, o tamanho e o negrito podem herdar do trecho anterior: confira e ajuste (links e marcadores costumam sair maiores; corrija para 11).
- Evite Ctrl+A: apagou a cópia inteira em uma tentativa anterior (foi desfeito com Ctrl+Z).
- Imagem: arraste o arquivo para o campo Imagem ou use Inserir → Imagem; confira que ficou no campo certo e sem cobrir texto.
- Ao colar um link, confira se ficou clicável e na fonte do restante.
- Se a aba do Chrome do grupo de ferramentas desaparecer, recrie o grupo e navegue de novo para o documento.
- Ao final, confira se aparece o aviso "Leave site?" ao sair do documento e descarte alterações apenas se tiver certeza de que tudo foi salvo.
