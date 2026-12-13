import aiosqlite

DB_NAME = "finance.db"


async def init_db() -> None:
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                amount REAL NOT NULL,
                tx_type TEXT NOT NULL CHECK(tx_type IN ('income', 'expense')),
                category TEXT NOT NULL,
                tx_date TEXT NOT NULL,
                note TEXT
            )
            """
        )
        await db.commit()


async def get_db():
    async with aiosqlite.connect(DB_NAME) as db:
        db.row_factory = aiosqlite.Row
        yield db