import os
import sqlite3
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
          email TEXT NOT NULL UNIQUE, phone TEXT DEFAULT ''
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
          FOREIGN KEY(event_id) REFERENCES events(id)
        );
        """)
        if conn.execute("SELECT COUNT(*) FROM events").fetchone()[0] == 0:
            conn.executemany("""INSERT INTO events
            (name,category,event_date,venue,price,capacity,description) VALUES(?,?,?,?,?,?,?)""", [
              ("UET Tech Seminar","Seminar","2027-01-15","UET Lahore Auditorium",500,100,"A seminar on technology and innovation."),
              ("Career Development Workshop","Workshop","2027-01-22","Main Campus Hall",300,60,"CV writing and interview skills."),
              ("Annual Music Night","Concert","2027-02-05","University Grounds",1000,150,"A student music event.")])

def rows(query, args=()):
    with connect() as conn:
        return conn.execute(query, args).fetchall()

def run(query, args=()):
    with connect() as conn:
        cur = conn.execute(query, args)
        conn.commit()
        return cur.lastrowid

def seats_left(event):
    confirmed = rows("SELECT COUNT(*) n FROM bookings WHERE event_id=? AND status='Confirmed'", (event["id"],))[0]["n"]
    return event["capacity"] - confirmed

init_db()
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

st.title("🎟️ Eventify")
st.caption("University Event Management Demo")

if not st.session_state.logged_in:
    st.subheader("Administrator login")
    with st.form("login"):
        password = st.text_input("Admin password", type="password")
        submitted = st.form_submit_button("Log in", type="primary")
    if submitted:
        if password == ADMIN_PASSWORD:
            st.session_state.logged_in = True
            st.rerun()
        else:
            st.error("Incorrect password. Please try again.")
    st.info("Demo password by default: eventify123. Change EVENTIFY_ADMIN_PASSWORD in hosting settings before sharing.")
    st.stop()

with st.sidebar:
    st.header("Eventify")
    page = st.radio("Navigation", ["Dashboard", "Events", "Attendees", "Bookings", "Budget"])
    if st.button("Log out"):
        st.session_state.logged_in = False
        st.rerun()

if page == "Dashboard":
    events = rows("SELECT * FROM events ORDER BY event_date")
    attendees = rows("SELECT COUNT(*) n FROM attendees")[0]["n"]
    booking_count = rows("SELECT COUNT(*) n FROM bookings WHERE status='Confirmed'")[0]["n"]
    revenue = rows("SELECT COALESCE(SUM(amount),0) n FROM bookings WHERE status='Confirmed'")[0]["n"]
    a,b,c,d = st.columns(4)
    a.metric("Events", len(events)); b.metric("Attendees", attendees)
    c.metric("Confirmed bookings", booking_count); d.metric("Revenue", f"Rs. {revenue:,.2f}")
    st.subheader("Upcoming events")
    if events:
        st.dataframe([{"Event":e["name"],"Category":e["category"],"Date":e["event_date"],"Venue":e["venue"],"Price (Rs.)":e["price"],"Seats left":seats_left(e)} for e in events], use_container_width=True, hide_index=True)
    else: st.info("No events yet.")

elif page == "Events":
    st.subheader("Events")
    with st.expander("➕ Create event", expanded=True):
        with st.form("create_event", clear_on_submit=True):
            name=st.text_input("Event name"); category=st.selectbox("Category",["Seminar","Workshop","Concert","Sports","Other"])
            event_date=st.date_input("Event date", value=date.today()); venue=st.text_input("Venue")
            price=st.number_input("Ticket price (Rs.)", min_value=0.0, step=50.0); capacity=st.number_input("Capacity", min_value=1, step=1)
            description=st.text_area("Description")
            if st.form_submit_button("Create event"):
                if name.strip() and venue.strip():
                    run("INSERT INTO events(name,category,event_date,venue,price,capacity,description) VALUES(?,?,?,?,?,?,?)",(name.strip(),category,event_date.isoformat(),venue.strip(),price,int(capacity),description.strip()))
                    st.success("Event created."); st.rerun()
                else: st.error("Enter an event name and venue.")
    events=rows("SELECT * FROM events ORDER BY event_date DESC")
    for e in events:
        with st.container(border=True):
            st.markdown(f"**{e['name']}** · {e['category']}  \n{e['event_date']} · {e['venue']}  \nRs. {e['price']:,.2f} · {seats_left(e)} / {e['capacity']} seats left")
            st.caption(e["description"] or "No description")
            if st.button("Delete event", key=f"del_event_{e['id']}"):
                used=rows("SELECT COUNT(*) n FROM bookings WHERE event_id=?",(e["id"],))[0]["n"]
                if used: st.error("This event has booking history and cannot be deleted.")
                else:
                    run("DELETE FROM events WHERE id=?",(e["id"],)); st.success("Event deleted."); st.rerun()

elif page == "Attendees":
    st.subheader("Attendees")
    with st.form("add_attendee", clear_on_submit=True):
        name=st.text_input("Full name"); email=st.text_input("Email"); phone=st.text_input("Phone")
        if st.form_submit_button("Register attendee"):
            if not name.strip() or "@" not in email or "." not in email.split("@")[-1]:
                st.error("Enter a name and valid email address.")
            else:
                try:
                    run("INSERT INTO attendees(name,email,phone) VALUES(?,?,?)",(name.strip(),email.strip(),phone.strip()))
                    st.success("Attendee registered."); st.rerun()
                except sqlite3.IntegrityError: st.error("That email address is already registered.")
    data=rows("SELECT * FROM attendees ORDER BY id DESC")
    st.dataframe([dict(x) for x in data], use_container_width=True, hide_index=True) if data else st.info("No attendees registered.")

elif page == "Bookings":
    st.subheader("Bookings")
    attendees=rows("SELECT * FROM attendees ORDER BY name")
    events=rows("SELECT * FROM events ORDER BY name")
    if not attendees: st.warning("Register at least one attendee before creating a booking.")
    elif not events: st.warning("Create an event before creating a booking.")
    else:
        with st.form("new_booking"):
            attendee_map={f"{x['name']} — {x['email']}":x["id"] for x in attendees}
            event_map={f"{x['name']} — {x['event_date']} (seats left: {seats_left(x)})":x["id"] for x in events}
            attendee_label=st.selectbox("Attendee",list(attendee_map))
            event_label=st.selectbox("Event",list(event_map))
            ticket=st.selectbox("Ticket type",["Regular","Student","VIP"])
            method=st.selectbox("Payment method",["Cash","Card","Mobile Wallet"])
            if st.form_submit_button("Confirm booking"):
                eid=event_map[event_label]; event=next(x for x in events if x["id"]==eid)
                if seats_left(event)<=0: st.error("This event is fully booked.")
                else:
                    factor={"Regular":1.0,"Student":0.8,"VIP":1.5}[ticket]
                    amount=round(event["price"]*factor,2)
                    run("INSERT INTO bookings(attendee_id,event_id,ticket_type,amount,status,booked_at) VALUES(?,?,?,?, 'Confirmed',?)",(attendee_map[attendee_label],eid,ticket,amount,datetime.now().strftime("%Y-%m-%d %H:%M")))
                    st.success(f"{ticket} booking confirmed: Rs. {amount:,.2f}. {method} payment simulated; no money was collected.")
                    st.rerun()
    bookings=rows("""SELECT b.id,b.ticket_type,b.amount,b.status,b.booked_at,a.name attendee,e.name event
                     FROM bookings b JOIN attendees a ON a.id=b.attendee_id JOIN events e ON e.id=b.event_id ORDER BY b.id DESC""")
    if bookings:
        for b in bookings:
            left,right=st.columns([5,1])
            left.write(f"**#{b['id']} {b['attendee']}** — {b['event']} · {b['ticket_type']} · Rs. {b['amount']:,.2f} · {b['status']} · {b['booked_at']}")
            if b["status"]=="Confirmed" and right.button("Cancel",key=f"cancel_{b['id']}"):
                run("UPDATE bookings SET status='Cancelled' WHERE id=? AND status='Confirmed'",(b["id"],)); st.rerun()
    else: st.info("No bookings yet.")

elif page == "Budget":
    st.subheader("Budget")
    events=rows("SELECT * FROM events ORDER BY name")
    revenue=rows("SELECT COALESCE(SUM(amount),0) n FROM bookings WHERE status='Confirmed'")[0]["n"]
    expenses=rows("SELECT COALESCE(SUM(amount),0) n FROM expenses")[0]["n"]
    a,b,c=st.columns(3); a.metric("Revenue",f"Rs. {revenue:,.2f}"); b.metric("Expenses",f"Rs. {expenses:,.2f}"); c.metric("Balance",f"Rs. {revenue-expenses:,.2f}")
    if events:
        event_map={f"{e['name']} — {e['event_date']}":e["id"] for e in events}
        with st.form("expense",clear_on_submit=True):
            event_label=st.selectbox("Event",list(event_map)); item=st.text_input("Expense description")
            amount=st.number_input("Amount (Rs.)",min_value=0.0,step=50.0)
            if st.form_submit_button("Record expense"):
                if item.strip():
                    run("INSERT INTO expenses(event_id,item,amount) VALUES(?,?,?)",(event_map[event_label],item.strip(),amount)); st.success("Expense recorded."); st.rerun()
                else: st.error("Enter an expense description.")
    data=rows("SELECT x.id,x.item,x.amount,e.name event FROM expenses x JOIN events e ON e.id=x.event_id ORDER BY x.id DESC")
    if data: st.dataframe([dict(x) for x in data],use_container_width=True,hide_index=True)
    else: st.info("No expenses recorded.")

st.divider()
st.caption("Eventify is a class demonstration. Cash/Card/Mobile Wallet selections are simulated; no payments are processed.")
