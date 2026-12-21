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
          FOREIGN KEY(event_id) REFERENCES events(id)
        );
        """)
        # Add the user-login field to databases created by an older version.
        attendee_columns = [r["name"] for r in conn.execute("PRAGMA table_info(attendees)").fetchall()]
        if "password_hash" not in attendee_columns:
            conn.execute("ALTER TABLE attendees ADD COLUMN password_hash TEXT")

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

def make_password_hash(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 200_000).hex()
    return f"{salt}${digest}"

def password_matches(password, stored_hash):
    if not stored_hash or "$" not in stored_hash:
        return False
    salt, expected = stored_hash.split("$", 1)
    actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 200_000).hex()
    return secrets.compare_digest(actual, expected)

if "portal" not in st.session_state:
    st.session_state.portal = None
if "user_id" not in st.session_state:
    st.session_state.user_id = None
if "user_name" not in st.session_state:
    st.session_state.user_name = None

st.title("🎟️ Eventify")
st.caption("University Event Management Demo")

if st.session_state.portal is None:
    st.subheader("Welcome to Eventify")
    st.write("Choose how you want to continue.")
    admin_col, user_col = st.columns(2)
    with admin_col:
        st.markdown("### 🔐 Admin Portal")
        st.write("Manage events, attendees, bookings and the event budget.")
        if st.button("Continue as Admin", type="primary", use_container_width=True):
            st.session_state.portal = "admin_login"
            st.rerun()
    with user_col:
        st.markdown("### 🎟️ User Portal")
        st.write("Explore events, register, book tickets and view your bookings.")
        if st.button("Continue as User", use_container_width=True):
            st.session_state.portal = "user"
            st.rerun()
    st.stop()

if st.session_state.portal == "admin_login":
    st.subheader("Administrator login")
    with st.form("admin_login"):
        password = st.text_input("Admin password", type="password")
        submitted = st.form_submit_button("Log in", type="primary")
    if submitted:
        if password == ADMIN_PASSWORD:
            st.session_state.portal = "admin"
            st.rerun()
        else:
            st.error("Incorrect password. Please try again.")
    st.info("Change EVENTIFY_ADMIN_PASSWORD in hosting settings before sharing.")
    if st.button("Back to portal selection"):
        st.session_state.portal = None
        st.rerun()
    st.stop()

if st.session_state.portal == "user":
    st.subheader("User Portal")
    login_tab, register_tab = st.tabs(["Log in", "Create account"])

    with login_tab:
        with st.form("user_login"):
            login_email = st.text_input("Email address", key="user_login_email")
            login_password = st.text_input("Password", type="password", key="user_login_password")
            login_submit = st.form_submit_button("Log in", type="primary")
        if login_submit:
            account = rows("SELECT * FROM attendees WHERE lower(email)=lower(?)", (login_email.strip(),))
            if account and password_matches(login_password, account[0]["password_hash"]):
                st.session_state.user_id = account[0]["id"]
                st.session_state.user_name = account[0]["name"]
                st.session_state.portal = "user_logged_in"
                st.rerun()
            else:
                st.error("Email or password is incorrect. If you registered before this update, create a user password using the Create account tab.")

    with register_tab:
        with st.form("user_register", clear_on_submit=True):
            reg_name = st.text_input("Full name")
            reg_email = st.text_input("Email address")
            reg_phone = st.text_input("Phone number (optional)")
            reg_password = st.text_input("Create password", type="password")
            reg_confirm = st.text_input("Confirm password", type="password")
            reg_submit = st.form_submit_button("Create account", type="primary")
        if reg_submit:
            valid_email = "@" in reg_email and "." in reg_email.split("@")[-1]
            if not reg_name.strip() or not valid_email:
                st.error("Enter your name and a valid email address.")
            elif len(reg_password) < 8:
                st.error("Use a password with at least 8 characters.")
            elif reg_password != reg_confirm:
                st.error("The passwords do not match.")
            else:
                existing = rows("SELECT * FROM attendees WHERE lower(email)=lower(?)", (reg_email.strip(),))
                hashed = make_password_hash(reg_password)
                if existing:
                    if existing[0]["password_hash"]:
                        st.error("An account already exists with this email. Please log in.")
                    else:
                        run("UPDATE attendees SET password_hash=?, name=?, phone=? WHERE id=?",
                            (hashed, reg_name.strip(), reg_phone.strip(), existing[0]["id"]))
                        st.success("Account created. You can now log in.")
                else:
                    run("INSERT INTO attendees(name,email,phone,password_hash) VALUES(?,?,?,?)",
                        (reg_name.strip(), reg_email.strip(), reg_phone.strip(), hashed))
                    st.success("Account created. You can now log in.")

    if st.button("Back to portal selection"):
        st.session_state.portal = None
        if st.session_state.portal == "user_logged_in":
            st.sidebar.header("🎟️ Eventify User")
    st.sidebar.write(f"Hello, {st.session_state.user_name}!")
    user_page = st.sidebar.radio("Navigation", ["Browse events", "My bookings"])
    if st.sidebar.button("Log out"):
        st.session_state.portal = None
        st.session_state.user_id = None
        st.session_state.user_name = None
        st.rerun()

    if user_page == "Browse events":
        st.subheader("Upcoming events")
        events = rows("SELECT * FROM events WHERE event_date >= ? ORDER BY event_date", (date.today().isoformat(),))
        if not events:
            st.info("There are no upcoming events at the moment.")
        for event in events:
            with st.container(border=True):
                st.markdown(f"### {event['name']}")
                st.write(f"**Category:** {event['category']}  ·  **Date:** {event['event_date']}  ·  **Venue:** {event['venue']}")
                st.write(event["description"] or "No description available.")
                st.write(f"**Ticket price:** Rs. {event['price']:,.2f}  ·  **Seats left:** {seats_left(event)}")
                with st.form(f"user_book_{event['id']}"):
                    ticket_type = st.selectbox("Ticket type", ["Regular", "Student", "VIP"], key=f"user_ticket_{event['id']}")
                    book = st.form_submit_button("Book ticket", type="primary", disabled=seats_left(event) <= 0)
                if book:
                    factor = {"Regular": 1.0, "Student": 0.8, "VIP": 1.5}[ticket_type]
                    amount = round(event["price"] * factor, 2)
                    try:
                        run("INSERT INTO bookings(attendee_id,event_id,ticket_type,amount,status,booked_at) VALUES(?,?,?,?, 'Confirmed',?)",
                            (st.session_state.user_id, event["id"], ticket_type, amount, datetime.now().strftime("%Y-%m-%d %H:%M")))
                        st.success(f"Booking confirmed! Total: Rs. {amount:,.2f}. Payment is simulated; no money was collected.")
                        st.rerun()
                    except sqlite3.IntegrityError:
                        st.error("We couldn't complete this booking. Please try again.")

    elif user_page == "My bookings":
        st.subheader("My bookings")
        my_bookings = rows("""SELECT b.id,b.ticket_type,b.amount,b.status,b.booked_at,e.name event,e.event_date,e.venue
                              FROM bookings b JOIN events e ON e.id=b.event_id
                              WHERE b.attendee_id=? ORDER BY b.id DESC""", (st.session_state.user_id,))
        if not my_bookings:
            st.info("You haven't booked any events yet.")
        for booking in my_bookings:
            with st.container(border=True):
                st.markdown(f"**{booking['event']}**")
                st.write(f"Date: {booking['event_date']} · Venue: {booking['venue']}")
                st.write(f"Ticket: {booking['ticket_type']} · Amount: Rs. {booking['amount']:,.2f}")
                st.write(f"Status: {booking['status']} · Booking time: {booking['booked_at']}")
                if booking["status"] == "Confirmed":
                    if st.button("Cancel booking", key=f"user_cancel_{booking['id']}"):
                        run("UPDATE bookings SET status='Cancelled' WHERE id=? AND attendee_id=? AND status='Confirmed'",
                            (booking["id"], st.session_state.user_id))
                        st.success("Booking cancelled.")
                        st.rerun()
    st.stop()

if st.session_state.portal == "admin":
    with st.sidebar:
        st.header("Eventify Admin")
        page = st.radio("Navigation", ["Dashboard", "Events", "Attendees", "Bookings", "Budget"])
        if st.button("Log out"):
            st.session_state.portal = None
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
        st.rerun()
    st.stop()
