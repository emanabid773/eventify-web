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
