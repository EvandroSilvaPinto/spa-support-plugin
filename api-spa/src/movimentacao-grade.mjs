import { ErroSpa } from './spa-http.mjs';

const digitos = /^[1-9]\d*$/;
export const limpar = valor => String(valor ?? '').replace(/\s+/gu, ' ').trim();
export const normalizar = valor => limpar(valor).normalize('NFD').replace(/\p{M}/gu, '').toLowerCase();
const camposGrade = {
  id: ['id', 'procedure_id', 'procedure id', 'id da procedure', 'id interno'],
  responsavel: ['responsavel atual', 'responsavel'],
  passo: ['passo atual', 'passo'],
  movimento: ['ultimo movimento'],
  definitivo: ['definitivo'],
  provisorio: ['provisorio'],
};

export function falhar(codigo) {
  return new ErroSpa(422, codigo);
}

export async function controle(locator, codigo, opcional = false) {
  const total = await locator.count();
  if (total === 1) return locator;
  if (!total && opcional) return undefined;
  throw falhar(codigo);
}

export async function lerGrade(pagina, ids, nativa = false) {
  const grades = [];
  for (const tabela of await pagina.getByRole('table').all()) {
    const cabecalho = (await tabela.getByRole('columnheader').allTextContents()).map(normalizar);
    const checkbox = tabela.locator(nativa ? 'tbody input[type="checkbox"][name="procedure_ids[]"]' : 'tbody input[type="checkbox"]');
    const indices = Object.fromEntries(Object.entries(camposGrade).map(([nome, aliases]) => [
      nome, aliases.map(alias => cabecalho.indexOf(alias)).find(indice => indice >= 0) ?? -1,
    ]));
    if (await tabela.isVisible() && await checkbox.count() && (indices.id >= 0 || indices.passo >= 0 || indices.responsavel >= 0 || indices.movimento >= 0)) {
      grades.push({ tabela, indices });
    }
  }
  if (grades.length !== 1) throw falhar('grade_nao_conferida');
  const { tabela, indices } = grades[0];
  const outrasPaginas = await pagina.locator('.pagination a:visible, .pagination button:visible, .paginate_button.next:visible, .dt-paging-button.next:visible')
    .evaluateAll(controles => controles.some(el => {
      const rotulo = (el.getAttribute('aria-label') ?? el.textContent).normalize('NFD')
        .replace(/\p{M}/gu, '').trim().toLowerCase();
      const seguinte = el.rel === 'next' || el.classList.contains('next') || /^(proxim[ao]|next|[›»])$/.test(rotulo);
      return seguinte && !el.matches(':disabled, [aria-disabled="true"], .disabled') && !el.closest('li.disabled');
    }));
  if (outrasPaginas) throw falhar('lote_nao_conferido');
  const linhas = [];
  for (const linha of await tabela.locator('tbody > tr:visible').all()) {
    const celulas = await linha.locator(':scope > td').allTextContents();
    const valores = Object.fromEntries(Object.entries(indices).map(([chave, indice]) => [chave, limpar(celulas[indice])]));
    const checkbox = await controle(linha.locator(nativa ? 'input[type="checkbox"][name="procedure_ids[]"]:enabled' :
      'input[type="checkbox"]:enabled'), 'selecao_nao_conferida');
    const valorCheckbox = await checkbox.getAttribute('value');
    const metadado = await linha.getAttribute('data-procedure-id');
    const idsDaLinha = [...new Set([valores.id, valorCheckbox, metadado].filter(v => digitos.test(v ?? '')))];
    if (idsDaLinha.length !== 1) throw falhar('id_da_linha_nao_conferido');
    const [id] = idsDaLinha;
    if (nativa && (await checkbox.getAttribute('id') !== `procedure-${id}`
        || await linha.getAttribute('data-url') !== `/procedures/${id}`)) throw falhar('id_da_linha_nao_conferido');
    const { responsavel, passo, movimento, definitivo, provisorio } = valores;
    linhas.push({ checkbox, estado: {
      id, responsavel: responsavel || null, passo: passo || null,
      ...(movimento && { ultimo_movimento: movimento }),
      stp: (passo || movimento).match(/\bSTP\d+\b/i)?.[0].toUpperCase() ?? null,
      ...(definitivo && { definitivo }), ...(provisorio && { provisorio }),
    } });
  }
  if (linhas.length !== ids.length || new Set(linhas.map(x => x.estado.id)).size !== ids.length
      || linhas.some(x => !ids.includes(x.estado.id))) throw falhar('lote_nao_conferido');
  return linhas.sort((a, b) => ids.indexOf(a.estado.id) - ids.indexOf(b.estado.id));
}

export function verificarDestino(estado, destino, opcoes, pedido) {
  if (destino.responsavel && normalizar(estado.responsavel) !== normalizar(destino.responsavel.nome)) return false;
  if (destino.passo && estado.stp !== destino.passo.codigo
      && (estado.stp || normalizar(estado.passo) !== normalizar(destino.passo.nome))) return false;
  for (const campo of ['definitivo', 'provisorio']) {
    if (pedido[campo] === undefined) continue;
    const esperado = opcoes[campo] ? ['sim', 'true'] : ['nao', 'false'];
    if (!esperado.includes(normalizar(estado[campo]))) return false;
  }
  return true;
}
