"""O que vale para a suíte inteira.

Hoje, uma coisa só: o cache da conferência de sessão (`app/sessoes_validas.py`,
docs/48 §3) é estado de MÓDULO, e um teste que deixasse uma conta guardada
nele decidiria a sessão do teste seguinte — que tem outro banco falso.
"""

import pytest

from app import sessoes_validas


@pytest.fixture(autouse=True)
def _cache_das_sessoes_vazio():
    sessoes_validas.esquecer_tudo()
    yield
    sessoes_validas.esquecer_tudo()
