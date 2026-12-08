import sqlite3
from pathlib import Path

class Database:
    def __init__(self, data_dir):
        Path(data_dir).mkdir(parents=True, exist_ok=True)
        self.path = str(Path(data_dir) / "notre_agenda.db")
        self.conn = sqlite3.connect(self.path)
        self.conn.row_factory = sqlite3.Row
        self._create()

    def _create(self):
        self.conn.executescript("""
        PRAGMA foreign_keys=ON;
        CREATE TABLE IF NOT EXISTS people(
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE NOT NULL
        );
        CREATE TABLE IF NOT EXISTS categories(
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE NOT NULL,
            icon TEXT NOT NULL DEFAULT '📌'
        );
        CREATE TABLE IF NOT EXISTS events(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL, event_date TEXT NOT NULL, event_time TEXT NOT NULL,
            place TEXT DEFAULT '', person TEXT DEFAULT '', category TEXT DEFAULT 'Personnel',
            category_icon TEXT DEFAULT '📌', notes TEXT DEFAULT '',
            priority TEXT DEFAULT 'Normale', recurrence TEXT DEFAULT 'Aucune',
            checklist TEXT DEFAULT '', status TEXT DEFAULT 'À faire',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        """)
        self.conn.commit()

    def seed_categories(self):
        defaults = [("Travail","💼"),("Médecin","🩺"),("Hôpital","🏥"),
                    ("Accompagnement","👥"),("Courses","🛒"),("Personnel","💜"),
                    ("Administratif","📄"),("Loisirs","🎉")]
        self.conn.executemany("INSERT OR IGNORE INTO categories(name,icon) VALUES(?,?)", defaults)
        self.conn.commit()

    def seed_people(self):
        for name in ("Fred", "Isa"):
            self.add_person(name)

    def people(self):
        return [dict(r) for r in self.conn.execute("SELECT * FROM people ORDER BY name")]

    def categories(self):
        return [dict(r) for r in self.conn.execute("SELECT * FROM categories ORDER BY name")]

    def add_person(self, name):
        self.conn.execute("INSERT OR IGNORE INTO people(name) VALUES(?)", (name,))
        self.conn.commit()

    def events(self):
        sql = """SELECT e.*, COALESCE(c.icon,'📌') AS category_icon
                 FROM events e LEFT JOIN categories c ON c.name=e.category
                 ORDER BY e.event_date, e.event_time"""
        return [dict(r) for r in self.conn.execute(sql)]

    def add_event(self, p):
        self.conn.execute("""INSERT INTO events
            (title,event_date,event_time,place,person,category,notes,priority,recurrence,checklist)
            VALUES(?,?,?,?,?,?,?,?,?,?)""",
            (p["title"],p["event_date"],p["event_time"],p["place"],p["person"],
             p["category"],p["notes"],p["priority"],p["recurrence"],p["checklist"]))
        self.conn.commit()

    def update_event(self, event_id, p):
        self.conn.execute("""UPDATE events SET title=?,event_date=?,event_time=?,place=?,
            person=?,category=?,notes=?,priority=?,recurrence=?,checklist=? WHERE id=?""",
            (p["title"],p["event_date"],p["event_time"],p["place"],p["person"],
             p["category"],p["notes"],p["priority"],p["recurrence"],p["checklist"],event_id))
        self.conn.commit()

    def update_status(self, event_id, status):
        self.conn.execute("UPDATE events SET status=? WHERE id=?", (status,event_id))
        self.conn.commit()

    def delete_event(self, event_id):
        self.conn.execute("DELETE FROM events WHERE id=?", (event_id,))
        self.conn.commit()

    def all_tables(self):
        return {
            "people": [dict(r) for r in self.conn.execute("SELECT * FROM people")],
            "categories": [dict(r) for r in self.conn.execute("SELECT * FROM categories")],
            "events": [dict(r) for r in self.conn.execute("SELECT * FROM events")]
        }

    def restore_tables(self, data):
        with self.conn:
            self.conn.execute("DELETE FROM events")
            self.conn.execute("DELETE FROM people")
            self.conn.execute("DELETE FROM categories")
            for row in data.get("people", []):
                self.conn.execute("INSERT OR IGNORE INTO people(id,name) VALUES(?,?)",(row.get("id"),row["name"]))
            for row in data.get("categories", []):
                self.conn.execute("INSERT OR IGNORE INTO categories(id,name,icon) VALUES(?,?,?)",
                                  (row.get("id"),row["name"],row.get("icon","📌")))
            for row in data.get("events", []):
                keys = ["id","title","event_date","event_time","place","person","category",
                        "notes","priority","recurrence","checklist","status","created_at"]
                vals = [row.get(k) for k in keys]
                self.conn.execute("""INSERT INTO events(id,title,event_date,event_time,place,person,
                    category,notes,priority,recurrence,checklist,status,created_at)
                    VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""", vals)
