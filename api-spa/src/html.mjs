import { JSDOM } from 'jsdom';

const { DOMParser } = new JSDOM('').window;
const parser = new DOMParser();

export function lerDocumento(html) {
  return parser.parseFromString(html, 'text/html');
}

export function texto(elementos) {
  return Array.from(elementos, elemento => elemento.textContent).join('');
}

export function celulasDaLinha(linha) {
  return Array.from(linha.children).filter(celula => celula.localName === 'td');
}
