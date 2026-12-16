from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_wtf.csrf import CSRFProtect

db = SQLAlchemy()
migrate = Migrate()
csrf = CSRFProtect()


# ---------- ordem alfabética de verdade ----------
# O banco ordena texto byte a byte: "Calabresa c/ catupiry" ia depois de "Calabresa c/ Mussarela" e "Água" ia
# para o fim da lista. name_order(coluna) ordena sem diferenciar maiúsculas nem acentos.
import sqlite3
import unicodedata

from sqlalchemy import event
from sqlalchemy.engine import Engine
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.sql.expression import ColumnElement


def name_key(text):
    return unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode().casefold()


def _compare_names(a, b):
    ka, kb = (name_key(a), a or ""), (name_key(b), b or "")
    return (ka > kb) - (ka < kb)


@event.listens_for(Engine, "connect")
def _register_name_collation(dbapi_connection, _record):
    if isinstance(dbapi_connection, sqlite3.Connection):
        dbapi_connection.create_collation("NOME", _compare_names)


class name_order(ColumnElement):
    """Para usar em order_by: nome em ordem alfabética, ignorando maiúsculas e acentos."""

    inherit_cache = False

    def __init__(self, column):
        self.column = column


@compiles(name_order)
def _name_order_default(element, compiler, **kw):
    return "lower(%s)" % compiler.process(element.column, **kw)


@compiles(name_order, "sqlite")
def _name_order_sqlite(element, compiler, **kw):
    return "%s COLLATE NOME" % compiler.process(element.column, **kw)
