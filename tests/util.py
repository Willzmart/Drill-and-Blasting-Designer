from pathlib import Path

from streamlit.testing.v1 import AppTest

RAIZ = Path(__file__).parents[1]


def abrir(pagina=None, at=None):
    """Abre la app (o cambia de página conservando la sesión)."""
    at = at or AppTest.from_file(str(RAIZ / "app.py"), default_timeout=120).run()
    if pagina:
        at._page_hash = at.session_state["_pags"][pagina]._script_hash
        at.run()
    return at


def por_etiqueta(lista, texto):
    return next(w for w in lista if w.label.startswith(texto))
