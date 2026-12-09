from .changes_flows import flows_action
from .changes_mesa import mesa_de
from .changes_move import move_procedures
from .changes_scripts import original_responsible, script_action


COMMANDS = {
    'spa-mesa-de': mesa_de,
    'spa-mover-processos': move_procedures,
    'spa-script': script_action,
    'spa-responsavel-original': original_responsible,
    'spa-fluxos': flows_action,
}
