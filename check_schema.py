from app import create_app
app = create_app()
with app.app_context():
    from common.database import ConnectionPool
    conn = ConnectionPool.get_instance().get()
    cursor = conn.cursor()
    cursor.execute("SELECT COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_NAME = 'users' ORDER BY ORDINAL_POSITION")
    print("Users columns:", [r[0] for r in cursor.fetchall()])
    conn.close()
