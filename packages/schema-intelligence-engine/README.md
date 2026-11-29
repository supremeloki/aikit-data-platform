# schema-intel

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

Schema intelligence for text-to-SQL: semantic column-role classification, FK relationship inference with JOIN rendering, sample-driven catalog building, and keyword search across every column.

## 🚀 Overview

Text-to-SQL systems need to *understand* a schema, not just list it. `schema-intel` classifies each column into semantic roles (identifier, timestamp, money, contact, flag, count) from its name, infers foreign-key relationships (`user_id` → `users`) and renders them as ready-made JOIN clauses, builds catalogs from sample rows with type inference, and exposes a keyword index — ask "created" and get `users.created_at` back.

## ✨ Features

- **Semantic roles:** regex-driven classification — identifier / timestamp / money / contact / flag / count / attribute
- **Relationship inference:** FK naming conventions resolved to `JoinPath` objects; `as_sql()` emits the JOIN clause
- **Sample-driven catalog:** infer integer/float/text/boolean types plus nullability from up to 5 sample rows
- **Semantic search:** term-indexed lookup over tables/columns/descriptions with limits
- **Typed lookups:** unknown table/column raise distinct errors
- **Zero dependencies**

## 🚧 Structure

```
schema-intelligence-engine/
├── src/schema_intel/
│   ├── __init__.py
│   └── core.py
├── tests/
│   └── test_core.py
├── README.md
└── pyproject.toml
```

## 📦 Installation

```bash
git clone https://github.com/supremeloki/schema-intelligence-engine.git
cd schema-intelligence-engine
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
```

## 📋 Requirements

- Python 3.11+
- No runtime dependencies

## 🏃 Quick Start

```python
from schema_intel import (
    RelationshipInferrer, SchemaCatalog,
    SemanticSearchIndex, TableSchema,
    build_catalog_from_rows,
)

catalog = build_catalog_from_rows({
    "users": [{"id": "1", "email": "a@x.com", "created_at": "2024-01-01"}],
    "orders": [{"order_id": "7", "user_id": "1", "total_price": "9.99"}],
})

for path in RelationshipInferrer().infer(catalog):
    print(path.as_sql())

index = SemanticSearchIndex(catalog)
print(index.find_columns("price"))
```

## 🔧 Error Handling

```text
SchemaIntelligenceError   # unknown table lookups
UnknownColumnError        # table.column misses
```

## 🧪 Testing

```bash
pytest tests/ -v
```

## 📝 Code Quality

- Full type hints (`X | None` style), frozen schemas/paths
- Zero comments — names carry the meaning
- Role patterns compiled once at module level

## 📄 License

MIT — see [LICENSE](LICENSE).

## 👤 Author

**Kooroush Masoumi** - [kooroushmasoumi@gmail.com](mailto:kooroushmasoumi@gmail.com)

---

⭐ Star this repo if you find it useful!
