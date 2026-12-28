import { ErroSpa } from './spa-http.mjs';

const concorrencia = 2;
const duracaoIndice = 5 * 60_000;
const prazoCarga = 85_000;
const limite = 6;

function indisponivel(erro) {
  return [403, 404, 502].includes(erro.status);
}

export function criarIndicePassos({ listarFluxos, carregarPassos, consultarPasso, normalizar }) {
  const cache = new Map();
  let carga;

  async function atualizar(fluxos) {
    const fim = Date.now() + prazoCarga;
    let falhaSessao;
    let pendentes = fluxos.filter(id => (cache.get(id)?.validade ?? 0) <= Date.now());
    for (let rodada = 0; rodada < 3 && pendentes.length && Date.now() < fim; rodada++) {
      const fila = pendentes.values();
      const repetir = [];
      async function buscar() {
        for (const id of fila) {
          if (falhaSessao || Date.now() >= fim) break;
          try {
            const dados = await carregarPassos(id);
            cache.set(id, { ...dados, validade: Date.now() + duracaoIndice });
          } catch (erro) {
            if (!indisponivel(erro)) {
              falhaSessao = erro;
              break;
            }
            if (erro.status === 502 && erro.message === 'falha_na_consulta_spa') repetir.push(id);
            cache.set(id, { itens: [], parcial: true, validade: Date.now() + 30_000 });
          }
        }
      }
      await Promise.all(Array.from({ length: concorrencia }, buscar));
      if (falhaSessao) throw falhaSessao;
      pendentes = repetir;
    }
  }

  return async function buscar({ nome, codigo }) {
    if (!carga) {
      carga = (async () => {
        const fluxoVisivel = await listarFluxos();
        if (fluxoVisivel.ids.length > 500) throw new ErroSpa(422, 'catalogo_acima_do_limite');
        await atualizar(fluxoVisivel.ids);
        return fluxoVisivel;
      })().finally(() => { carga = undefined; });
    }
    const fluxoVisivel = await carga;
    const fluxos = fluxoVisivel.ids;

    const busca = nome && normalizar(nome);
    const corresponde = passo => codigo ? passo.codigo === codigo : normalizar(passo.nome).includes(busca);
    const candidatos = new Map();
    let parcial = fluxoVisivel.parcial;
    for (const id of fluxos) {
      const entrada = cache.get(id);
      if (!entrada || entrada.validade <= Date.now() || entrada.parcial) parcial = true;
      for (const passo of entrada?.itens ?? []) {
        if (corresponde(passo)) candidatos.set(passo.id, passo);
      }
    }
    if (cache.size > 500) {
      const visiveis = new Set(fluxos);
      for (const id of cache.keys()) if (!visiveis.has(id)) cache.delete(id);
    }

    const ordenados = [...candidatos.values()].sort((a, b) =>
      Number(normalizar(b.nome) === busca) - Number(normalizar(a.nome) === busca)
      || a.nome.localeCompare(b.nome, 'pt-BR') || a.id.localeCompare(b.id, 'en', { numeric: true }));
    const confirmados = await Promise.all(ordenados.slice(0, limite).map(async candidato => {
      try {
        const passo = await consultarPasso(candidato.id);
        if (passo?.fluxo_id === candidato.fluxo_id && corresponde(passo)) {
          return passo;
        }
      } catch (erro) {
        if (!indisponivel(erro)) throw erro;
      }
      parcial = true;
    }));
    return {
      itens: confirmados.filter(Boolean),
      ...(ordenados.length > limite && { mais: true }),
      ...(parcial && { parcial: true }),
    };
  };
}
