"""CLI command adapters for the read-only SPA lookup skills."""

from functools import partial

from .queries_flow import query_flow_id, query_flow_name, query_step
from .queries_people import query_person


COMMANDS = {
    "spa-fluxo-por-id": query_flow_id,
    "spa-fluxo-por-nome": query_flow_name,
    "spa-passo-por-id": partial(query_step, by_id=True),
    "spa-passo-por-nome": partial(query_step, by_id=False),
    "spa-pessoa-por-id": partial(query_person, mode="usuario"),
    "spa-pessoa-por-nome": partial(query_person, mode="nome"),
    "spa-pessoa-por-people": partial(query_person, mode="people"),
}
