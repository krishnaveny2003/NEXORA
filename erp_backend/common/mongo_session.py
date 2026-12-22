"""Small synchronous MongoDB unit-of-work for the existing service models.

The service models retain SQLAlchemy's declarative metadata as a schema and
query-expression language, while all runtime persistence is performed through
PyMongo collections. This keeps the API layer stable during the datastore
migration without retaining a relational database connection.
"""

from __future__ import annotations

import operator
import re
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any
from uuid import UUID

from bson.decimal128 import Decimal128
from pymongo import MongoClient
from pymongo.errors import DuplicateKeyError
from sqlalchemy import UniqueConstraint
from sqlalchemy.exc import IntegrityError
from sqlalchemy.types import Numeric
from sqlalchemy.sql import operators
from sqlalchemy.sql.elements import (
    BinaryExpression,
    BooleanClauseList,
    BindParameter,
    UnaryExpression,
)


_COMPARISONS = {
    operators.eq: operator.eq,
    operators.ne: operator.ne,
    operators.gt: operator.gt,
    operators.ge: operator.ge,
    operators.lt: operator.lt,
    operators.le: operator.le,
    operators.is_: operator.is_,
    operators.is_not: operator.is_not,
    operators.in_op: lambda left, right: left in right,
    operators.not_in_op: lambda left, right: left not in right,
}


def _bson_value(value: Any) -> Any:
    if isinstance(value, UUID):
        return str(value)
    if isinstance(value, Decimal):
        return Decimal128(value)
    if isinstance(value, dict):
        return {key: _bson_value(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_bson_value(item) for item in value]
    return value


def _python_value(value: Any) -> Any:
    if isinstance(value, Decimal128):
        return value.to_decimal()
    if isinstance(value, dict):
        return {key: _python_value(item) for key, item in value.items() if key != "_id"}
    if isinstance(value, list):
        return [_python_value(item) for item in value]
    return value


def _column_name(expr: Any) -> str:
    return expr.key if hasattr(expr, "key") else expr.name


def _operand(expr: Any, row: Any) -> Any:
    if isinstance(expr, BindParameter):
        return expr.value
    if hasattr(expr, "key") and hasattr(expr, "table"):
        return getattr(row, expr.key, None)
    return expr


def _matches(expression: Any, row: Any) -> bool:
    if isinstance(expression, BooleanClauseList):
        checks = (_matches(child, row) for child in expression.clauses)
        return all(checks) if expression.operator is operators.and_ else any(checks)
    if isinstance(expression, BinaryExpression):
        left, right = _operand(expression.left, row), _operand(expression.right, row)
        compare = _COMPARISONS.get(expression.operator)
        if compare:
            try:
                return bool(compare(left, right))
            except (TypeError, ValueError):
                if isinstance(left, datetime) and isinstance(right, datetime):
                    left = left.replace(tzinfo=timezone.utc) if left.tzinfo is None else left.astimezone(timezone.utc)
                    right = right.replace(tzinfo=timezone.utc) if right.tzinfo is None else right.astimezone(timezone.utc)
                    return bool(compare(left, right))
                return False
        if expression.operator in (operators.like_op, operators.ilike_op):
            if left is None or right is None:
                return False
            pattern = "^" + re.escape(str(right)).replace("%", ".*").replace("_", ".") + "$"
            flags = re.IGNORECASE if expression.operator is operators.ilike_op else 0
            return bool(re.match(pattern, str(left), flags))
    if isinstance(expression, UnaryExpression):
        if expression.operator is operators.is_true:
            return bool(_operand(expression.element, row))
        if expression.operator is operators.is_false:
            return not _operand(expression.element, row)
    # SQLAlchemy may wrap a plain boolean expression in a grouping node.
    element = getattr(expression, "element", None)
    if element is not None and element is not expression:
        return _matches(element, row)
    return bool(expression)


def _default_value(column: Any) -> Any:
    default = column.default
    if default is None:
        return None
    if default.is_scalar:
        return default.arg
    if default.is_callable:
        try:
            return default.arg(None)
        except TypeError:
            return default.arg()
    return None


def _update_value(column: Any) -> Any:
    default = column.onupdate
    if default is None:
        return datetime.now(timezone.utc)
    if default.is_scalar:
        return default.arg
    if default.is_callable:
        try:
            return default.arg(None)
        except TypeError:
            return default.arg()
    return datetime.now(timezone.utc)


class MongoQuery:
    def __init__(self, session: "MongoSession", model: type, expressions=(), orderings=()):
        self.session = session
        self.model = model
        self.expressions = tuple(expressions)
        self.orderings = tuple(orderings)
        self._offset = 0
        self._limit = None

    def filter(self, *expressions: Any) -> "MongoQuery":
        return MongoQuery(self.session, self.model, self.expressions + expressions, self.orderings)

    def filter_by(self, **values: Any) -> "MongoQuery":
        expressions = tuple(getattr(self.model, key) == value for key, value in values.items())
        return self.filter(*expressions)

    def options(self, *_options: Any) -> "MongoQuery":
        return self

    def order_by(self, *orderings: Any) -> "MongoQuery":
        return MongoQuery(self.session, self.model, self.expressions, self.orderings + orderings)

    def offset(self, value: int) -> "MongoQuery":
        self._offset = max(0, value)
        return self

    def limit(self, value: int) -> "MongoQuery":
        self._limit = max(0, value)
        return self

    def _rows(self) -> list:
        rows = [self.session._hydrate(self.model, doc) for doc in self.session._collection(self.model).find()]
        for row in rows:
            self.session._populate_relationships(row)
        for expression in self.expressions:
            rows = [row for row in rows if _matches(expression, row)]
        for ordering in reversed(self.orderings):
            descending = isinstance(ordering, UnaryExpression) and ordering.modifier is operators.desc_op
            col = ordering.element if isinstance(ordering, UnaryExpression) else ordering
            key = _column_name(col)
            rows.sort(key=lambda row: (getattr(row, key, None) is None, getattr(row, key, None)), reverse=descending)
        return rows

    def all(self) -> list:
        rows = self._rows()
        end = None if self._limit is None else self._offset + self._limit
        return rows[self._offset:end]

    def first(self):
        rows = self.limit(1).all()
        return rows[0] if rows else None

    def one(self):
        rows = self.all()
        if len(rows) != 1:
            raise ValueError(f"Expected exactly one {self.model.__name__}; found {len(rows)}")
        return rows[0]

    def one_or_none(self):
        rows = self.limit(2).all()
        if len(rows) > 1:
            raise ValueError(f"Expected at most one {self.model.__name__}; found more")
        return rows[0] if rows else None

    def count(self) -> int:
        return len(self._rows())

    def yield_per(self, batch_size: int):
        yield from self.all()

    def delete(self, synchronize_session=False) -> int:
        rows = self._rows()
        key = self.model.__table__.primary_key.columns.values()[0].key
        values = [getattr(row, key) for row in rows]
        if not values:
            return 0
        result = self.session._collection(self.model).delete_many({key: {"$in": values}})
        self.session._forget(self.model, values)
        return result.deleted_count


class MongoSession:
    def __init__(self, database, client=None):
        self.database = database
        self.client = client
        self._pending: list[Any] = []
        self._deleted: list[Any] = []
        self._tracked: dict[tuple[type, Any], tuple[Any, dict]] = {}

    def _collection(self, model: type):
        return self.database[model.__table__.name]

    def query(self, model, *entities):
        if entities:
            raise NotImplementedError("Projected queries should be expressed as Mongo aggregation pipelines")
        return MongoQuery(self, model)

    def add(self, instance):
        if instance not in self._pending:
            self._pending.append(instance)

    def delete(self, instance):
        if instance not in self._deleted:
            self._deleted.append(instance)

    def _primary_key(self, model: type) -> str:
        return model.__table__.primary_key.columns.values()[0].key

    def _document(self, instance) -> dict:
        model = type(instance)
        data = {}
        for column in model.__table__.columns:
            key = column.key
            value = getattr(instance, key, None)
            if value is None and column.default is not None:
                value = _default_value(column)
                setattr(instance, key, value)
            if value is None and column.server_default is not None:
                value = datetime.now(timezone.utc)
                setattr(instance, key, value)
            if value is None and column.nullable and not column.primary_key:
                continue
            if value is not None and isinstance(column.type, Numeric) and not isinstance(value, Decimal):
                value = Decimal(str(value))
            if hasattr(value, "value") and hasattr(type(value), "__members__"):
                value = value.value
            data[key] = _bson_value(value)
        pk = self._primary_key(model)
        data["_id"] = data[pk]
        return data

    def _hydrate(self, model: type, document: dict):
        data = _python_value(document)
        key = self._primary_key(model)
        if key not in data and "_id" in document:
            data[key] = _python_value(document["_id"])
        for column in model.__table__.columns:
            if (
                column.key in data
                and isinstance(column.type, Numeric)
                and data[column.key] is not None
                and not isinstance(data[column.key], Decimal)
            ):
                data[column.key] = Decimal(str(data[column.key]))
            try:
                python_type = column.type.python_type
            except NotImplementedError:
                python_type = None
            if (
                column.key in data
                and python_type is UUID
                and isinstance(data[column.key], str)
            ):
                data[column.key] = UUID(data[column.key])
            if column.key in data and hasattr(column.type, "enum_class"):
                enum_type = column.type.enum_class
                if enum_type is not None:
                    try:
                        data[column.key] = enum_type(data[column.key])
                    except (ValueError, TypeError):
                        pass
        instance = model(**{name: value for name, value in data.items() if name in model.__table__.columns})
        identity = (model, getattr(instance, key))
        snapshot = {col.key: getattr(instance, col.key, None) for col in model.__table__.columns}
        self._tracked[identity] = (instance, snapshot)
        return instance

    def _populate_relationships(self, instance):
        mapper = type(instance).__mapper__
        for relation in mapper.relationships:
            target = relation.mapper.class_
            local_remote = relation.local_remote_pairs
            if not local_remote:
                continue
            local_column, remote_column = local_remote[0]
            if local_column.table is not type(instance).__table__:
                local_column, remote_column = remote_column, local_column
            local_value = getattr(instance, local_column.key, None)
            if local_value is None:
                setattr(instance, relation.key, [] if relation.uselist else None)
                continue
            target_filter = {remote_column.key: _bson_value(local_value)}
            documents = self._collection(target).find(target_filter)
            related = [self._hydrate(target, doc) for doc in documents]
            setattr(instance, relation.key, related if relation.uselist else (related[0] if related else None))

    def _forget(self, model, values):
        for value in values:
            self._tracked.pop((model, value), None)

    def flush(self):
        self._persist()

    def commit(self):
        self._persist()

    def _persist(self):
        try:
            for instance in self._pending:
                doc = self._document(instance)
                model = type(instance)
                pk = self._primary_key(model)
                self._collection(model).replace_one({pk: doc[pk]}, doc, upsert=True)
                self._tracked[(model, getattr(instance, pk))] = (
                    instance,
                    {col.key: getattr(instance, col.key, None) for col in model.__table__.columns},
                )
            self._pending.clear()
            for identity, (instance, snapshot) in list(self._tracked.items()):
                model, pk_value = identity
                current = {col.key: getattr(instance, col.key, None) for col in model.__table__.columns}
                if current != snapshot:
                    for column in model.__table__.columns:
                        if column.onupdate is not None and current[column.key] == snapshot[column.key]:
                            setattr(instance, column.key, _update_value(column))
                    doc = self._document(instance)
                    pk = self._primary_key(model)
                    self._collection(model).replace_one(
                        {pk: _bson_value(pk_value)}, doc, upsert=True
                    )
                    self._tracked[identity] = (instance, current)
            for instance in self._deleted:
                model = type(instance)
                pk = self._primary_key(model)
                value = getattr(instance, pk)
                self._collection(model).delete_one({pk: _bson_value(value)})
                self._forget(model, [value])
            self._deleted.clear()
        except DuplicateKeyError as exc:
            raise IntegrityError("MongoDB unique constraint violation", {}, exc) from exc

    def refresh(self, instance):
        model = type(instance)
        key = self._primary_key(model)
        document = self._collection(model).find_one({key: _bson_value(getattr(instance, key))})
        if document:
            fresh = self._hydrate(model, document)
            for column in model.__table__.columns:
                setattr(instance, column.key, getattr(fresh, column.key, None))
            self._tracked[(model, getattr(instance, key))] = (
                instance,
                {column.key: getattr(instance, column.key, None) for column in model.__table__.columns},
            )

    def rollback(self):
        self._pending.clear()
        self._deleted.clear()

    def close(self):
        if self.client is not None:
            self.client.close()


def initialize_mongo(uri: str, database_name: str, model_modules: tuple[str, ...]) -> MongoSession:
    import importlib

    client = MongoClient(
        uri,
        uuidRepresentation="standard",
        tz_aware=True,
        serverSelectionTimeoutMS=5000,
    )
    database = client[database_name]
    models = []
    for module_name in model_modules:
        module = importlib.import_module(module_name)
        models.extend(
            value for value in vars(module).values()
            if isinstance(value, type) and hasattr(value, "__table__")
        )
    for model in set(models):
        collection = database[model.__table__.name]
        indexed_columns = set()
        for column in model.__table__.columns:
            if column.unique and not column.primary_key:
                collection.create_index(column.key, unique=True, sparse=column.nullable)
                indexed_columns.add(column.key)
        for index in model.__table__.indexes:
            if index.unique:
                names = tuple(column.key for column in index.columns)
                if not set(names).issubset(indexed_columns):
                    collection.create_index([(name, 1) for name in names], unique=True)
                    indexed_columns.update(names)
        for constraint in model.__table__.constraints:
            columns = getattr(constraint, "columns", None)
            if isinstance(constraint, UniqueConstraint) and columns:
                names = tuple(column.key for column in columns)
                if set(names).issubset(indexed_columns):
                    continue
                collection.create_index(
                    [(name, 1) for name in names],
                    unique=True,
                    name=constraint.name or "_".join(names) + "_unique",
                )
                indexed_columns.update(names)
    client.admin.command("ping")
    return MongoSession(database, client)
