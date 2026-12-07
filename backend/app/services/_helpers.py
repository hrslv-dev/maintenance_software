"""Peças reutilizadas pelos Services: limite da transação e busca obrigatória."""

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Protocol, TypeVar

import sqlalchemy.orm as orm

from app.domain.exceptions import NotFoundError

T = TypeVar("T", covariant=True)


@contextmanager
def unit_of_work(session: orm.Session) -> Iterator[None]:
    """Delimita um caso de uso de escrita: tudo é confirmado ou nada é.

    Os repositories só fazem ``flush`` (enviam o SQL, mas a transação segue
    aberta). Ao sair do bloco sem erro, ``commit`` torna as mudanças
    permanentes. Em qualquer exceção, ``rollback`` desfaz tudo o que o caso de
    uso já havia enviado, e a exceção é relançada para a camada de cima
    (a API a traduz em resposta HTTP). Nunca engole o erro.
    """
    try:
        yield
        session.commit()
    except Exception:
        session.rollback()
        raise


class _FindsById(Protocol[T]):
    def search_by_id(self, model_id: int) -> T | None: ...


def get_or_404(repository: _FindsById[T], resource: str, entity_id: int) -> T:
    """Devolve a entidade ou levanta ``NotFoundError``.

    Fica nos Services, não no ``GenericRepository``: o repository responde
    "achei ou não" (``None``); decidir que a ausência é um erro de domínio é
    papel do caso de uso. ``resource`` é a chave usada em ``NotFoundError``
    ("machine", "subset", ...).
    """
    entity = repository.search_by_id(entity_id)
    if entity is None:
        raise NotFoundError(resource, entity_id)
    return entity
