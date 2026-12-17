-- BASE v01: volume de processos criados por fluxo.
-- Duplique esta pergunta antes de preencher o recorte.
-- Confirme o tipo e o fuso de created_at. Use início inclusivo e fim exclusivo.
-- Parâmetros vazios bloqueiam o recorte: este modelo não é um indicador publicado.
WITH parametros AS (
    SELECT NULL::bigint AS fluxo_id,
           NULL::timestamp AS inicio,
           NULL::timestamp AS fim_exclusivo
), base AS (
    SELECT p.id AS processo_id, p.flow_id AS fluxo_id
    FROM public.procedures p
    JOIN parametros r ON p.flow_id = r.fluxo_id
    WHERE r.inicio < r.fim_exclusivo
      AND p.created_at >= r.inicio
      AND p.created_at < r.fim_exclusivo
)
SELECT fluxo_id, COUNT(DISTINCT processo_id) AS processos_criados
FROM base
GROUP BY fluxo_id
ORDER BY fluxo_id;
