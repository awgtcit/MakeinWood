"""Check ProductRepository.sync_variants upsert/insert/deactivate branching.
Run: python test_sync_variants.py  (no DB — cursor is mocked)
"""
import json
from products.repository import ProductRepository


class FakeCursor:
    def __init__(self, existing_ids):
        self._existing = [(i,) for i in existing_ids]
        self.calls = []  # (sql_first_word, params)

    def execute(self, sql, params=()):
        self._last = sql
        s = sql.strip().split()[0].upper()
        # tag UPDATE ... is_active = 0 (deactivate) vs generic UPDATE (upsert)
        tag = s
        if s == "UPDATE" and "is_active = 0" in sql:
            tag = "DEACTIVATE"
        self.calls.append((tag, params))

    def fetchall(self):
        return self._existing


class FakeTxn:
    def __init__(self, cursor):
        self._c = cursor
    def cursor(self):
        return self._c


def run():
    repo = ProductRepository()

    # existing v1 (kept, edited), v2 (removed). incoming: v1 (edit) + new row.
    cur = FakeCursor(existing_ids=["v1", "v2"])
    txn = FakeTxn(cur)
    variants = [
        {"id": "v1", "price": 12000, "quantity": 5, "sku": "TK-L",
         "option_values": {"Material": "Teak", "Size": "Large"}},
        {"price": 8000, "quantity": 10, "option_values": {"Material": "Teak", "Size": "Small"},
         "image_url": "/static/images/products/teak-small.jpg"},
    ]
    repo.sync_variants("prod-1", variants, txn)

    tags = [c[0] for c in cur.calls]
    assert tags[0] == "SELECT", tags
    assert tags.count("UPDATE") == 1, f"expected 1 upsert-update, got {tags}"
    assert tags.count("INSERT") == 1, f"expected 1 insert, got {tags}"
    assert tags.count("DEACTIVATE") == 1, f"expected v2 deactivated, got {tags}"

    # v2 is the one deactivated
    deact = [c for c in cur.calls if c[0] == "DEACTIVATE"][0]
    assert "v2" in deact[1], deact

    # name derived from option_values for the new insert; options stored as JSON
    ins = [c for c in cur.calls if c[0] == "INSERT"][0]
    assert "Teak / Small" in ins[1], ins[1]
    assert json.dumps({"Material": "Teak", "Size": "Small"}) in ins[1], ins[1]
    assert "/static/images/products/teak-small.jpg" in ins[1], ins[1]  # variant image stored

    # None means "don't touch variants" (no calls at all)
    cur2 = FakeCursor(existing_ids=["v1"])
    repo.sync_variants("prod-1", None, FakeTxn(cur2))
    assert cur2.calls == [], cur2.calls

    # empty list deactivates everything (all variants removed in edit)
    cur3 = FakeCursor(existing_ids=["v1", "v2"])
    repo.sync_variants("prod-1", [], FakeTxn(cur3))
    assert [c[0] for c in cur3.calls].count("DEACTIVATE") == 2, cur3.calls

    print("sync_variants OK")


if __name__ == "__main__":
    run()
