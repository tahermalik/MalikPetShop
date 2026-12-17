from database.db import get_connection

conn = get_connection()
cur = conn.cursor()

# cur.execute("""
# CREATE TABLE IF NOT EXISTS product_embeddings (
#     product_id TEXT PRIMARY KEY,
#     productName TEXT,
#     description TEXT,
#     usp TEXT,
#     embedding VECTOR(1536)
# );
# """)

# cur.execute("""
# alter table product_embeddings add column productName TEXT
# """)


#### schema for the table holding the embeddings for the advice stuff
cur.execute("""
CREATE TABLE IF NOT EXISTS advice_embeddings (
    information TEXT,
    embedding VECTOR(1536)
);
""")


conn.commit()
cur.close()
conn.close()

print("Table created ✅")