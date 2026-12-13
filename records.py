from typing import List, Optional
import aiosqlite
from fastapi import APIRouter, Depends, HTTPException, Query, status

from auth import verify_api_key
from database import get_db
from schemas import TransactionCreate, TransactionResponse, TransactionUpdate

router = APIRouter(
    prefix="/records",
    tags=["records"],
    dependencies=[Depends(verify_api_key)],
)


@router.post("", response_model=TransactionResponse, status_code=status.HTTP_201_CREATED)
async def create_record(
    payload: TransactionCreate,
    db: aiosqlite.Connection = Depends(get_db),
):
    cursor = await db.execute(
        """
        INSERT INTO transactions (title, amount, tx_type, category, tx_date, note)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            payload.title,
            payload.amount,
            payload.tx_type,
            payload.category,
            payload.tx_date.isoformat(),
            payload.note,
        ),
    )
    await db.commit()
    record_id = cursor.lastrowid

    async with db.execute(
        "SELECT * FROM transactions WHERE id = ?",
        (record_id,),
    ) as cursor:
        row = await cursor.fetchone()

    return dict(row)


@router.get("", response_model=List[TransactionResponse])
async def list_records(
    tx_type: Optional[str] = Query(default=None, pattern="^(income|expense)$"),
    category: Optional[str] = Query(default=None),
    db: aiosqlite.Connection = Depends(get_db),
):
    query = "SELECT * FROM transactions WHERE 1=1"
    params = []

    if tx_type:
        query += " AND tx_type = ?"
        params.append(tx_type)

    if category:
        query += " AND category = ?"
        params.append(category)

    query += " ORDER BY tx_date DESC, id DESC"

    async with db.execute(query, params) as cursor:
        rows = await cursor.fetchall()

    return [dict(row) for row in rows]


@router.get("/summary")
async def get_summary(db: aiosqlite.Connection = Depends(get_db)):
    async with db.execute(
        """
        SELECT
            COALESCE(SUM(CASE WHEN tx_type = 'income' THEN amount ELSE 0 END), 0) AS total_income,
            COALESCE(SUM(CASE WHEN tx_type = 'expense' THEN amount ELSE 0 END), 0) AS total_expense
        FROM transactions
        """
    ) as cursor:
        row = await cursor.fetchone()

    total_income = float(row["total_income"])
    total_expense = float(row["total_expense"])

    return {
        "total_income": total_income,
        "total_expense": total_expense,
        "balance": total_income - total_expense,
    }


@router.get("/{record_id}", response_model=TransactionResponse)
async def get_record(
    record_id: int,
    db: aiosqlite.Connection = Depends(get_db),
):
    async with db.execute(
        "SELECT * FROM transactions WHERE id = ?",
        (record_id,),
    ) as cursor:
        row = await cursor.fetchone()

    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Record not found",
        )

    return dict(row)


@router.put("/{record_id}", response_model=TransactionResponse)
async def update_record(
    record_id: int,
    payload: TransactionUpdate,
    db: aiosqlite.Connection = Depends(get_db),
):
    async with db.execute(
        "SELECT * FROM transactions WHERE id = ?",
        (record_id,),
    ) as cursor:
        existing = await cursor.fetchone()

    if existing is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Record not found",
        )

    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        return dict(existing)

    if "tx_date" in updates and updates["tx_date"] is not None:
        updates["tx_date"] = updates["tx_date"].isoformat()

    set_clause = ", ".join(f"{col} = ?" for col in updates.keys())
    values = list(updates.values()) + [record_id]

    await db.execute(
        f"UPDATE transactions SET {set_clause} WHERE id = ?",
        values,
    )
    await db.commit()

    async with db.execute(
        "SELECT * FROM transactions WHERE id = ?",
        (record_id,),
    ) as cursor:
        updated = await cursor.fetchone()

    return dict(updated)


@router.delete("/{record_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_record(
    record_id: int,
    db: aiosqlite.Connection = Depends(get_db),
):
    async with db.execute(
        "DELETE FROM transactions WHERE id = ?",
        (record_id,),
    ) as cursor:
        await db.commit()
        if cursor.rowcount == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Record not found",
            )

    return None