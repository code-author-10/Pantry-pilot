import os
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from fastapi.testclient import TestClient

tmp = tempfile.TemporaryDirectory()
os.environ["APP_DB_PATH"] = str(Path(tmp.name) / "test.sqlite3")
from backend.main import app


class APITest(unittest.TestCase):
    def setUp(self):
        Path(os.environ["APP_DB_PATH"]).unlink(missing_ok=True)
        self.ctx = TestClient(app)
        self.client = self.ctx.__enter__()

    def tearDown(self):
        self.ctx.__exit__(None, None, None)

    def test_health(self):
        self.assertEqual(self.client.get("/api/health").json(), {"status": "ok"})

    def test_recipe_match_changes(self):
        d = self.client.get("/api/pantry").json()
        self.assertTrue(d["recipes"][0]["score"] == 100)
        data = self.client.post(
            "/api/items",
            json={
                "name": "garlic",
                "quantity": "3 cloves",
                "category": "Produce",
                "expires": str(date.today() + timedelta(days=3)),
            },
        )
        self.assertEqual(data.status_code, 201)
        stew = next(
            x
            for x in self.client.get("/api/pantry").json()["recipes"]
            if x["name"] == "Chickpea tomato stew"
        )
        self.assertEqual(stew["score"], 100)
        self.client.delete("/api/items/" + str(data.json()["id"]))
        stew = next(
            x
            for x in self.client.get("/api/pantry").json()["recipes"]
            if x["name"] == "Chickpea tomato stew"
        )
        self.assertIn("garlic", stew["missing"])

    def test_expired_ingredient(self):
        self.client.post(
            "/api/items",
            json={
                "name": "garlic",
                "quantity": "1",
                "category": "Produce",
                "expires": str(date.today() - timedelta(days=1)),
            },
        )
        stew = next(
            x
            for x in self.client.get("/api/pantry").json()["recipes"]
            if x["name"] == "Chickpea tomato stew"
        )
        self.assertIn("garlic", stew["missing"])
