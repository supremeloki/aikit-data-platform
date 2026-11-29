import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pytest

from schema_intel import (
    SchemaCatalog,
    SchemaIntelligenceError,
    SemanticSearchIndex,
    TableSchema,
    build_catalog_from_rows,
)
from schema_intel.core import ColumnSchema, RelationshipInferrer


@pytest.fixture
def catalog():
    catalog = SchemaCatalog()
    catalog.add_table(TableSchema(name="users", columns=(
        ColumnSchema(name="id", data_type="integer", nullable=False),
        ColumnSchema(name="email", data_type="text"),
        ColumnSchema(name="created_at", data_type="timestamp"),
    )))
    catalog.add_table(TableSchema(name="orders", columns=(
        ColumnSchema(name="order_id", data_type="integer"),
        ColumnSchema(name="user_id", data_type="integer"),
        ColumnSchema(name="total_price", data_type="float"),
    )))
    return catalog


def test_column_role_detection(catalog):
    users = catalog.table("users")
    roles = users.columns_by_role()
    assert any(c.name == "id" for c in roles.get("identifier", []))
    assert any(c.name == "created_at" for c in roles.get("timestamp", []))


def test_money_and_flag_roles():
    table = TableSchema(name="payments", columns=(
        ColumnSchema(name="total_amount", data_type="float"),
        ColumnSchema(name="is_refunded", data_type="boolean"),
        ColumnSchema(name="item_count", data_type="integer"),
    ))
    roles = table.columns_by_role()
    assert "money" in roles
    assert "flag" in roles
    assert "count" in roles


def test_unknown_table_raises(catalog):
    with pytest.raises(SchemaIntelligenceError):
        catalog.table("ghost")


def test_unknown_column_raises(catalog):
    users = catalog.table("users")
    with pytest.raises(Exception):
        users.column("wizardry")


def test_catalog_built_from_sample_rows():
    rows = {
        "products": [
            {"product_id": "1", "title": "Widget", "price": "9.99"},
            {"product_id": "2", "title": "Gadget", "price": "19.99"},
        ]
    }
    catalog = build_catalog_from_rows(rows)
    products = catalog.table("products")
    by_name = {c.name: c for c in products.columns}
    assert by_name["product_id"].data_type == "integer"
    assert by_name["price"].data_type == "float"
    assert by_name["title"].data_type == "text"


def test_relationship_inferrer_finds_fk_join(catalog):
    paths = RelationshipInferrer().infer(catalog)
    fk_paths = [p for p in paths if p.via_column == "user_id"]
    assert fk_paths
    path = fk_paths[0]
    assert {path.from_table, path.to_table} == {"users", "orders"}


def test_join_path_renders_sql(catalog):
    paths = RelationshipInferrer().infer(catalog)
    if paths:
        sql = paths[0].as_sql()
        assert "JOIN" in sql
        assert "=" in sql


def test_semantic_search_finds_columns_by_keyword(catalog):
    index = SemanticSearchIndex(catalog)
    hits = index.find_columns("created")
    assert ("users", "created_at") in hits
    price_hits = index.find_columns("price")
    assert ("orders", "total_price") in price_hits


def test_semantic_search_respects_limit(catalog):
    index = SemanticSearchIndex(catalog)
    assert len(index.find_columns("e", limit=2)) <= 2


def test_nullable_inferred_from_samples():
    rows = {"t": [{"v": "1"}, {"v": None}, {"v": "3"}]}
    catalog = build_catalog_from_rows(rows)
    column = catalog.table("t").columns[0]
    assert column.nullable is True
