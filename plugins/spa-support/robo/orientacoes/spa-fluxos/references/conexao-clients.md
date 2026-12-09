# Conexão local com o Edge

No Codex, invoque `$spa-support:spa-fluxos`. No Claude Code, use `/spa-support:spa-fluxos`. Prepare o Python e conecte o robô ao Edge conforme o [guia do robô](../../../USO.md). Use a aba e o perfil em que o usuário tem acesso ao SPA. Após instalar ou atualizar o plugin, abra uma nova sessão do cliente para carregar as skills atualizadas.

Use `sessao` para reconhecer o ambiente, o usuário e a mesa. O fluxo de entrada com Google e o fluxo com credencial do Windows estão no guia do robô. Se o Edge pedir autorização para a conexão ou para um segundo fator, o usuário conclui essa etapa no navegador.

Use `spa_robo.py` em todas as etapas executadas pela IA. Quando o robô devolver um impedimento de conexão ou uma operação sem cobertura, relate o que foi verificado e indique ao usuário a etapa manual necessária. Após essa etapa, retome pelo robô.
