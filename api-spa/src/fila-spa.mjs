import { ErroSpa } from './spa-http.mjs';

export function criarFilaSpa({ concorrencia, limiteEspera, esperaMs }) {
  const pendentes = [];
  let ativos = 0;
  let fechada = false;

  function iniciarProxima() {
    if (fechada || ativos >= concorrencia || !pendentes.length) return;
    const { tarefa, resolver, rejeitar, timer } = pendentes.shift();
    clearTimeout(timer);
    ativos++;
    Promise.resolve().then(tarefa).then(resolver, rejeitar).finally(() => {
      ativos--;
      iniciarProxima();
    });
  }

  function executar(tarefa) {
    if (fechada) return Promise.reject(new ErroSpa(503, 'sessao_spa_necessaria'));
    if (ativos >= concorrencia && pendentes.length >= limiteEspera) {
      return Promise.reject(new ErroSpa(429, 'fila_spa_ocupada'));
    }
    return new Promise((resolver, rejeitar) => {
      const entrada = { tarefa, resolver, rejeitar };
      entrada.timer = setTimeout(() => {
        pendentes.splice(pendentes.indexOf(entrada), 1);
        rejeitar(new ErroSpa(429, 'fila_spa_expirada'));
      }, esperaMs);
      pendentes.push(entrada);
      iniciarProxima();
    });
  }

  function fechar() {
    fechada = true;
    for (const { timer, rejeitar } of pendentes.splice(0)) {
      clearTimeout(timer);
      rejeitar(new ErroSpa(503, 'sessao_spa_necessaria'));
    }
  }

  return { executar, fechar };
}
