import asyncio
import json
import os
from contextlib import asynccontextmanager
from pathlib import Path

import asyncpg
from fastmcp import FastMCP
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / ".env")
EVENTS_PATH = Path(__file__).resolve().parent / "events.json"

mcp = FastMCP(name="Event Server")


@asynccontextmanager
async def database():
    """Open a database connection and always close it."""
    # statement_cache_size=0 also works with Neon's pooled connection string
    conn = await asyncpg.connect(os.environ["DATABASE_URL"], statement_cache_size=0)
    try:
        yield conn
    finally:
        await conn.close()


async def read_events_text() -> str:
    return await asyncio.to_thread(EVENTS_PATH.read_text, encoding="utf-8")


async def load_events() -> list[dict]:
    return json.loads(await read_events_text())


async def find_event(event_name: str, place: str, date: str) -> dict | None:
    for e in await load_events():
        if (e["event_name"].lower() == event_name.strip().lower()
                and e["event_place"].lower() == place.strip().lower()
                and e["event_date"] == date.strip()):
            return e
    return None


@mcp.tool()
async def buy_ticket(name: str, seat_number: int, block_number: str,
                     event_name: str, place: str, date: str) -> dict:
    """Book a seat for an event."""
    event = await find_event(event_name, place, date)
    if event is None:
        return {"status": "error", "message": "Event Not Found"}

    try:
        async with database() as db:
            ticket_id = await db.fetchval(
                """INSERT INTO Events (name, seat_number, block_number, event_name,
                       event_category, price, place, event_date)
                   VALUES ($1,$2,$3,$4,$5,$6,$7,$8) RETURNING id""",
                name, seat_number, block_number.strip().upper(),
                event["event_name"], event["event_category"],
                event["price_per_ticket"], event["event_place"],
                event["event_date"],
            )
    except asyncpg.IntegrityConstraintViolationError as err:
        return {"status": "error", "message": str(err)}

    return {"status": "ok", "id": ticket_id,
            "price": event["price_per_ticket"],
            "category": event["event_category"]}


@mcp.tool()
async def view_all_bookings() -> list[dict]:
    """View all bookings."""
    async with database() as db:
        rows = await db.fetch("SELECT * FROM Events ORDER BY id")
    return [dict(row) for row in rows]


@mcp.resource("events.json://india/all", mime_type="application/json")
async def all_events() -> str:
    """All events with place, ticket price and date (INR)."""
    return await read_events_text()


@mcp.tool()
async def view_events() -> list[dict]:
    """View all events."""
    return await load_events()


if __name__ == "__main__":
    mcp.run(transport="http", host="0.0.0.0", port=8080)





















# import json
# from fastmcp import FastMCP
# import sqlite3
# from pathlib import Path
# from contextlib import asynccontextmanager
# import aiosqlite
# import asyncio

# BASE = Path(__file__).resolve().parent
# DB_PATH = BASE / "mydata.db"
# EVENTS_PATH = BASE / "events.json"


# def init_db():
#     await with aiosqlite.connect(DB_PATH) as db:
#         await db.execute("""
#             CREATE TABLE IF NOT EXISTS Events (
#                 id             INTEGER PRIMARY KEY AUTOINCREMENT,
#                 name           TEXT    NOT NULL,
#                 seat_number    INTEGER NOT NULL,
#                 block_number   TEXT    NOT NULL,
#                 event_name     TEXT    NOT NULL,
#                 event_category TEXT    NOT NULL,
#                 price          REAL    NOT NULL,
#                 place          TEXT    NOT NULL,
#                 event_date     TEXT    NOT NULL,
#                 CHECK (seat_number BETWEEN 1 AND 50),
#                 CHECK (block_number IN ('A','B','C','D','E')),
#                 CHECK (price >= 0),
#                 UNIQUE (event_name, event_date, place, block_number, seat_number)
#             )
#         """)
#         await db.commit()


# @asynccontextmanager
# async def lifespan(server: FastMCP):
#     await init_db()
#     yield

# #Createľa FastMCP server instance
# mcp = FastMCP(name="Event Server")


# async def read_events_text() -> str:
#     return await asyncio.to_thread(EVENTS_PATH.read_text, encoding="utf-8")


# async def load_events() -> list[dict]:
#     return json.loads(await read_events_text())


# async def find_event(event_name: str, place: str, date: str) -> dict | None:
#     for e in await load_events():
#         if (e["event_name"].lower() == event_name.strip().lower()
#                 and e["event_place"].lower() == place.strip().lower()
#                 and e["event_date"] == date.strip()):
#             return e
#     return None


# @mcp.tool()
# async def buy_ticket(name: str, seat_number: int, block_number: str,
#                      event_name: str, place: str, date: str) -> dict:
#     """Book a seat for an event."""
#     event = await find_event(event_name, place, date)
#     if event is None:
#         return {"status": "error", "message": "Event Not Found"}

#     try:
#         async with aiosqlite.connect(DB_PATH) as db:
#             cur = await db.execute(
#                 """INSERT INTO Events (name, seat_number, block_number, event_name,
#                        event_category, price, place, event_date)
#                    VALUES (?,?,?,?,?,?,?,?)""",
#                 (name, seat_number, block_number.strip().upper(),
#                  event["event_name"], event["event_category"],
#                  event["price_per_ticket"], event["event_place"],
#                  event["event_date"]),
#             )
#             await db.commit()
#             ticket_id = cur.lastrowid
#     except (aiosqlite.IntegrityError, aiosqlite.OperationalError) as err:
#         return {"status": "error", "message": str(err)}

#     return {"status": "ok", "id": ticket_id,
#             "price": event["price_per_ticket"],
#             "category": event["event_category"]}

# @mcp.resource("events.json://india/all", mime_type="application/json")
# async def all_events() -> str:
#     """All events with place, ticket price and date (INR)."""
#     return await read_events_text()


# @mcp.tool()
# async def view_events() -> list[dict]:
#     """View all events."""
#     return await load_events()

# if __name__ == "__main__":  
#     mcp.run(transport="http",host="0.0.0.0",port=8080)