from contextlib import asynccontextmanager
from datetime import date, timedelta
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .db import db, one, rows

TITLE = "Pantry Pilot API"


@asynccontextmanager
async def lifespan(app):
    init_db()
    yield


app = FastAPI(title=TITLE, version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health():
    return {"status": "ok"}


def require(item):
    if item is None:
        raise HTTPException(404, "Record not found")
    return item


RECIPES = [
    {
        "name": "Garden grain bowl",
        "minutes": 20,
        "ingredients": ["rice", "tomato", "spinach", "chickpeas"],
        "steps": [
            "Cook the rice.",
            "Wash and chop tomatoes and spinach.",
            "Drain chickpeas, combine with rice and vegetables, and season to taste.",
        ],
    },
    {
        "name": "Chickpea tomato stew",
        "minutes": 25,
        "ingredients": ["chickpeas", "tomato", "onion", "garlic"],
        "steps": [
            "Sauté chopped onion and garlic.",
            "Add chopped tomatoes and chickpeas.",
            "Simmer until hot and tender. Season to taste.",
        ],
    },
    {
        "name": "Spinach egg skillet",
        "minutes": 12,
        "ingredients": ["egg", "spinach", "onion"],
        "steps": [
            "Sauté finely chopped onion and spinach.",
            "Crack eggs into the pan.",
            "Cook until eggs are fully set.",
        ],
    },
    {
        "name": "Banana oat breakfast",
        "minutes": 8,
        "ingredients": ["banana", "oats", "milk"],
        "steps": [
            "Cook oats with milk according to package directions.",
            "Slice banana and add to oats.",
        ],
    },
    {
        "name": "Tomato rice scramble",
        "minutes": 15,
        "ingredients": ["rice", "egg", "tomato", "onion"],
        "steps": [
            "Cook onion and tomatoes in a pan.",
            "Add cooked rice and beat in eggs.",
            "Stir until eggs are fully cooked.",
        ],
    },
]


def init_db():
    with db() as c:
        c.executescript("""CREATE TABLE IF NOT EXISTS items(id INTEGER PRIMARY KEY,name TEXT NOT NULL,quantity TEXT NOT NULL,category TEXT NOT NULL,expires TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS meta(seed INTEGER PRIMARY KEY);""")
        if not one(c, "SELECT seed FROM meta"):
            c.executemany(
                "INSERT INTO items(name,quantity,category,expires) VALUES (?,?,?,?)",
                [
                    (name, qty, cat, str(date.today() + timedelta(days=days)))
                    for name, qty, cat, days in [
                        ("spinach", "1 bag", "Produce", 1),
                        ("tomato", "4 pcs", "Produce", 2),
                        ("egg", "6 pcs", "Protein", 7),
                        ("rice", "1 kg", "Pantry", 40),
                        ("chickpeas", "2 cans", "Pantry", 30),
                        ("onion", "3 pcs", "Produce", 9),
                        ("milk", "500 ml", "Dairy", 4),
                    ]
                ],
            )
            c.execute("INSERT INTO meta VALUES(1)")


class Item(BaseModel):
    name: str = Field(min_length=1, max_length=70)
    quantity: str = Field(min_length=1, max_length=40)
    category: Literal["Produce", "Protein", "Dairy", "Pantry", "Other"]
    expires: date


@app.get("/api/pantry")
def pantry():
    with db() as c:
        items = rows(c, "SELECT * FROM items ORDER BY expires,id")
    for item in items:
        item["days_left"] = (date.fromisoformat(item["expires"]) - date.today()).days
    current = {i["name"].lower().strip() for i in items if i["days_left"] >= 0}
    soon = {i["name"].lower().strip() for i in items if 0 <= i["days_left"] <= 3}
    recipes = []
    for recipe in RECIPES:
        needed = set(recipe["ingredients"])
        matched = sorted(needed & current)
        recipes.append(
            {
                **recipe,
                "matched": matched,
                "missing": sorted(needed - current),
                "rescue": sorted(needed & soon),
                "score": round(100 * len(matched) / len(needed)),
            }
        )
    recipes.sort(key=lambda r: (r["score"], len(r["rescue"])), reverse=True)
    return {
        "items": items,
        "recipes": recipes,
        "expiring": sum(0 <= x["days_left"] <= 3 for x in items),
        "expired": sum(x["days_left"] < 0 for x in items),
    }


@app.post("/api/items", status_code=201)
def add_item(item: Item):
    if not item.name.strip() or not item.quantity.strip():
        raise HTTPException(422, "Name and quantity are required")
    with db() as c:
        cur = c.execute(
            "INSERT INTO items(name,quantity,category,expires) VALUES (?,?,?,?)",
            (
                item.name.strip().lower(),
                item.quantity.strip(),
                item.category,
                str(item.expires),
            ),
        )
        return {"id": cur.lastrowid}


@app.delete("/api/items/{item_id}")
def delete_item(item_id: int):
    with db() as c:
        require(one(c, "SELECT id FROM items WHERE id=?", (item_id,)))
        c.execute("DELETE FROM items WHERE id=?", (item_id,))
    return {"ok": True}


# Serve the compiled SPA when available; API routes remain higher priority.
DIST = Path(__file__).resolve().parents[1] / "frontend" / "dist"
if DIST.is_dir():
    app.mount("/", StaticFiles(directory=DIST, html=True), name="frontend")
