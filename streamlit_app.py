import os
import sqlite3
import hashlib
import secrets
from datetime import date, datetime
import streamlit as st

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("EVENTIFY_DB", os.path.join(BASE_DIR, "eventify.db"))
ADMIN_PASSWORD = os.environ.get("EVENTIFY_ADMIN_PASSWORD", "eventify123")

st.set_page_config(page_title="Eventify", page_icon="🎟️", layout="wide")

def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    with connect() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS events (
          id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, category TEXT NOT NULL,
          event_date TEXT NOT NULL, venue TEXT NOT NULL, price REAL NOT NULL CHECK(price >= 0),
          capacity INTEGER NOT NULL CHECK(capacity > 0), description TEXT DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS attendees (
          id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL,
          email TEXT NOT NULL UNIQUE, phone TEXT DEFAULT '', password_hash TEXT
        );
        CREATE TABLE IF NOT EXISTS bookings (
          id INTEGER PRIMARY KEY AUTOINCREMENT, attendee_id INTEGER NOT NULL, event_id INTEGER NOT NULL,
          ticket_type TEXT NOT NULL, amount REAL NOT NULL, status TEXT NOT NULL DEFAULT 'Confirmed',
          booked_at TEXT NOT NULL, FOREIGN KEY(attendee_id) REFERENCES attendees(id),
          FOREIGN KEY(event_id) REFERENCES events(id)
        );
        CREATE TABLE IF NOT EXISTS expenses (
          id INTEGER PRIMARY KEY AUTOINCREMENT, event_id INTEGER NOT NULL,
          item TEXT NOT NULL, amount REAL NOT NULL,
