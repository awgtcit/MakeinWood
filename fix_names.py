import json, sys
sys.path.insert(0, '.')
from common.database import ConnectionPool
from common.transaction import TransactionManager

with open('instance/config.json') as f:
    config = json.load(f)

conn_str = (
    f"DRIVER={{{config['DB_DRIVER']}}};"
    f"SERVER={config['DB_SERVER']},{config['DB_PORT']};"
    f"DATABASE={config['DB_NAME']};"
    f"UID={config['DB_USER']};"
    f"PWD={config['DB_PASSWORD']};"
    f"TrustServerCertificate=yes;"
)
ConnectionPool.initialize(conn_str)

with TransactionManager() as txn:
    cursor = txn.cursor()
    cursor.execute("""
        UPDATE users 
        SET full_name = TRIM(COALESCE(first_name,'') + ' ' + COALESCE(last_name,''))
        WHERE full_name IS NULL OR LEN(TRIM(full_name)) = 0
    """)
    print(f'Updated {cursor.rowcount} users with full_name from first+last name')
    txn.commit()
print('Done.')
