"""Conftest raiz do backend.

Coloca backend/src no sys.path para que os testes em backend/tests/
e backend/src/tests/ possam importar os pacotes src.* independentemente
do diretório de invocacao do pytest.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve() / "src"))
