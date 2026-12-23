import json
from fastmcp import FastMCP
import sqlite3
from pathlib import Path
from contextlib import closing

BASE = Path(__file__).resolve().parent
DB_PATH = BASE / "mydata.db"
EVENTS_PATH = BASE / "events.json"


#Createľa FastMCP server instance
mcp = FastMCP(name="Event Server")


def init_db():
    with closing(sqlite3.connect(DB_PATH)) as c, c:
        c.execute("""
            CREATE TABLE IF NOT EXISTS Events (
                id             INTEGER PRIMARY KEY AUTOINCREMENT,
                name           TEXT    NOT NULL,
                seat_number    INTEGER NOT NULL,
                block_number   TEXT    NOT NULL,
                event_name     TEXT    NOT NULL,
                event_category TEXT    NOT NULL,
                price          REAL    NOT NULL,
                place          TEXT    NOT NULL,
                event_date     TEXT    NOT NULL,
                CHECK (seat_number BETWEEN 1 AND 50),
                CHECK (block_number IN ('A','B','C','D','E')),
                CHECK (price >= 0),
                UNIQUE (event_name, event_date, place, block_number, seat_number)
            )
        """)

init_db()

def load_events():
    return json.loads(EVENTS_PATH.read_text(encoding="utf-8"))

def find_event(event_name , place, date):
    for e in load_events():
        if (e["event_name"].lower() == event_name.strip().lower()
                and e["event_place"].lower() == place.strip().lower()
                and e["event_date"] == date.strip()):
            return e
    return None


@mcp.tool()
def buy_ticket(name: str, seat_number: int, block_number: str,
               event_name: str, place: str, date: str) -> dict:
    '''Book Event'''

    event = find_event(event_name , place , date)

    if event is None:
        return {"status" : "error" , "message" : "Event Not Found"}
    
    try:
        with closing(sqlite3.connect(DB_PATH)) as c, c:
            cur = c.execute(
                """INSERT INTO Events (name, seat_number, block_number, event_name,
                       event_category, price, place, event_date)
                   VALUES (?,?,?,?,?,?,?,?)""",
                (name, seat_number, block_number.strip().upper(),
                 event["event_name"], event["event_category"],
                 event["price_per_ticket"], event["event_place"], event["event_date"]),
            )
    except sqlite3.IntegrityError as err:
        return {"status": "error", "message": str(err)}

    return {"status": "ok", "id": cur.lastrowid,
            "price": event["price_per_ticket"],
            "category": event["event_category"]}

@mcp.resource("events.json://india/all", mime_type="application/json")
def all_events() -> str:
    """All events with place, ticket price and date (INR)."""
    return Path(__file__).with_name("events.json").read_text(encoding="utf-8")


@mcp.tool()
def view_events() -> list[dict]:
    """View all events."""
    return load_events()

if __name__ == "__main__":
    mcp.run(transport="http",host="0.0.0.0",port=8080)