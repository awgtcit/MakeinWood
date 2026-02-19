"""
MakeinWood — Pagination Helper
"""


def paginate_query(query: str, page: int = 1, limit: int = 20) -> str:
    """
    Add OFFSET/FETCH to a SQL query for pagination.
    Returns the paginated query string with literal offset/limit values.
    Note: The base query MUST have an ORDER BY clause.
    """
    offset = (page - 1) * limit
    return f"{query} OFFSET {offset} ROWS FETCH NEXT {limit} ROWS ONLY"


def get_count_query(base_query: str) -> str:
    """
    Convert a SELECT ... FROM ... WHERE ... query to COUNT(*).
    This is a simple wrapper — complex queries may need custom count queries.
    """
    # Find the FROM clause and wrap everything after
    from_idx = base_query.upper().find("FROM")
    if from_idx == -1:
        raise ValueError("Cannot derive count query: no FROM clause found.")

    # Strip ORDER BY for count
    count_base = base_query[from_idx:]
    order_idx = count_base.upper().rfind("ORDER BY")
    if order_idx != -1:
        count_base = count_base[:order_idx]

    return f"SELECT COUNT(*) {count_base}"
