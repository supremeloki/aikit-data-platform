from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Sequence


class SchemaIntelligenceError(Exception):
    pass


class UnknownColumnError(SchemaIntelligenceError):
    pass


@dataclass(frozen=True)
class ColumnSchema:
    name: str
    data_type: str
    nullable: bool = True
    description: str | None = None
    sample_values: tuple[str, ...] = ()

    def semantic_role(self) -> str:
        lowered = self.name.lower()
        for role, pattern in ROLE_PATTERNS.items():
            if pattern.search(lowered):
                return role
        return "attribute"


ROLE_PATTERNS: dict[str, re.Pattern[str]] = {
    "identifier": re.compile(r"(^|_)(id|uuid|guid|key)$"),
    "timestamp": re.compile(r"(_at$|^created|^updated|^modified|^deleted)"),
    "money": re.compile(r"(price|cost|amount|total|balance|salary)"),
    "contact": re.compile(r"(email|phone|mobile|address)"),
    "flag": re.compile(r"^(is_|has_|can_)"),
    "count": re.compile(r"(count|quantity|qty|number)"),
}


@dataclass(frozen=True)
class TableSchema:
    name: str
    columns: tuple[ColumnSchema, ...]

    @property
    def column_names(self) -> tuple[str, ...]:
        return tuple(c.name for c in self.columns)

    def column(self, name: str) -> ColumnSchema:
        lowered = name.lower()
        for column in self.columns:
            if column.name.lower() == lowered:
                return column
        raise UnknownColumnError(f"{self.name}.{name}")

    def columns_by_role(self) -> dict[str, list[ColumnSchema]]:
        grouped: dict[str, list[ColumnSchema]] = {}
        for column in self.columns:
            grouped.setdefault(column.semantic_role(), []).append(column)
        return grouped


class SchemaCatalog:
    def __init__(self) -> None:
        self._tables: dict[str, TableSchema] = {}

    def add_table(self, schema: TableSchema) -> "SchemaCatalog":
        self._tables[schema.name.lower()] = schema
        return self

    def table(self, name: str) -> TableSchema:
        table = self._tables.get(name.lower())
        if table is None:
            raise SchemaIntelligenceError(f"unknown table: {name!r}")
        return table

    @property
    def table_names(self) -> tuple[str, ...]:
        return tuple(sorted(self._tables))


def build_catalog_from_rows(tables: dict[str, Sequence[dict[str, Any]]]) -> SchemaCatalog:
    catalog = SchemaCatalog()
    for table_name, rows in tables.items():
        if not rows:
            continue
        columns: list[ColumnSchema] = []
        for column_name in rows[0]:
            samples = tuple(str(row.get(column_name)) for row in rows[:5])
            columns.append(ColumnSchema(
                name=column_name,
                data_type=_infer_type(samples),
                nullable=any(row.get(column_name) is None for row in rows),
                sample_values=samples,
            ))
        catalog.add_table(TableSchema(name=table_name, columns=tuple(columns)))
    return catalog


def _infer_type(samples: Sequence[str]) -> str:
    numeric = all(_looks_numeric(s) for s in samples if s != "None")
    boolean = all(s.lower() in {"true", "false"} for s in samples)
    if boolean:
        return "boolean"
    if numeric and any("." in s for s in samples):
        return "float"
    if numeric:
        return "integer"
    return "text"


def _looks_numeric(value: str) -> bool:
    try:
        float(value)
        return True
    except ValueError:
        return False


@dataclass(frozen=True)
class JoinPath:
    from_table: str
    to_table: str
    via_column: str

    def as_sql(self) -> str:
        return (
            f"JOIN {self.to_table} ON "
            f"{self.from_table}.{self.via_column} = {self.to_table}.{self.via_column}"
        )


class RelationshipInferrer:
    FK_PATTERN = re.compile(r"^(.+)_(id|key)$")

    def infer(self, catalog: SchemaCatalog) -> list[JoinPath]:
        paths: list[JoinPath] = []
        table_names = catalog.table_names
        for source_name in table_names:
            source_table = catalog.table(source_name)
            for column in source_table.columns:
                match = self.FK_PATTERN.match(column.name.lower())
                if not match or column.name.lower() == "id":
                    continue
                referenced_entity = match.group(1)
                candidates = [
                    name for name in table_names
                    if name != source_name and (
                        name == referenced_entity
                        or name.rstrip("s") == referenced_entity
                        or self._has_column(catalog.table(name), "id")
                    )
                ]
                if not candidates:
                    continue
                direct = next(
                    (name for name in candidates
                     if name == referenced_entity or name.rstrip("s") == referenced_entity),
                    None,
                )
                if direct is not None:
                    paths.append(JoinPath(
                        from_table=source_name, to_table=direct,
                        via_column=column.name,
                    ))
                    continue
                target = next(
                    (name for name in candidates if self._has_id_pk(catalog.table(name))),
                    None,
                )
                if target is not None:
                    paths.append(JoinPath(
                        from_table=source_name, to_table=target,
                        via_column=column.name,
                    ))
        return paths

    @staticmethod
    def _has_column(table: TableSchema, column_name: str) -> bool:
        return any(c.name.lower() == column_name for c in table.columns)

    @staticmethod
    def _has_id_pk(table: TableSchema) -> bool:
        return any(c.name.lower() == "id" for c in table.columns)

    @staticmethod
    def _primary_key(table: TableSchema) -> str:
        identifiers = table.columns_by_role().get("identifier", [])
        return identifiers[0].name.lower() if identifiers else ""

    @staticmethod
    def _find_table_with_column(catalog: SchemaCatalog, column_name: str,
                                exclude: set[str]) -> str | None:
        for name in catalog.table_names:
            if name in exclude:
                continue
            table = catalog.table(name)
            if any(c.name.lower() == column_name.lower() for c in table.columns):
                return name
        return None

    @staticmethod
    def _find_table_named(catalog: SchemaCatalog, candidate: str) -> str | None:
        for name in catalog.table_names:
            if name == candidate or name.rstrip("s") == candidate:
                return name
        return None


class SemanticSearchIndex:
    def __init__(self, catalog: SchemaCatalog) -> None:
        self._entries: dict[str, list[tuple[str, str]]] = {}
        for table_name in catalog.table_names:
            table = catalog.table(table_name)
            for column in table.columns:
                terms = {table_name}
                terms.update(re.split(r"[_\s]+", column.name.lower()))
                if column.description:
                    terms.update(re.findall(r"\w+", column.description.lower()))
                for term in terms:
                    self._entries.setdefault(term, []).append((table_name, column.name))

    def find_columns(self, keyword: str, limit: int = 10) -> list[tuple[str, str]]:
        matches: list[tuple[str, str]] = []
        seen: set[tuple[str, str]] = set()
        for term, entries in sorted(self._entries.items()):
            if keyword.lower() in term:
                for entry in entries:
                    if entry not in seen:
                        seen.add(entry)
                        matches.append(entry)
                        if len(matches) >= limit:
                            return matches
        return matches
