"""Criação de sessões SQLAlchemy para uso nos repositories e models."""

from functools import cache

import sqlalchemy.orm as orm

from .engine import Engine_factory


@cache
def _session_factory() -> orm.sessionmaker[orm.Session]:
    """Cria a engine e a fábrica de sessões na PRIMEIRA chamada, não na importação.

    Antes, importar este módulo já lia o ``.env`` e montava a engine. Agora,
    importar a API (ou um teste que só precisa das rotas) não toca a
    configuração do banco. ``@cache`` garante uma única engine (e um único
    pool de conexões) por processo.
    """
    return orm.sessionmaker(bind=Engine_factory.create_db_engine())


def create_session() -> orm.Session:
    """Cria uma sessão; quem a utiliza controla commit, rollback e fechamento."""
    return _session_factory()()
