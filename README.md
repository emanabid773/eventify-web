# Eventify — Streamlit version

This is the Streamlit conversion of the supplied Eventify Flask project.

## Deploy free with Streamlit Community Cloud

1. Create or sign in to GitHub and create a repository (for example, `eventify-streamlit`).
2. Extract this ZIP on your computer.
3. Upload the **contents of this folder** to the repository root. The root must contain `streamlit_app.py` and `requirements.txt`.
4. Visit https://share.streamlit.io/ and sign in with GitHub.
5. Choose **Create app**, select the repository and branch, and set the main file path to `streamlit_app.py`.
6. Deploy. Open the generated public URL to use the app on a phone or computer.

## Demo login

Default password: `eventify123`

Change it before sharing: in Streamlit Community Cloud, open the app's **Settings → Secrets** and add:

```toml
EVENTIFY_ADMIN_PASSWORD = "choose-a-unique-demo-password"
```

## Features

- Dashboard counts, revenue, and remaining seats
- Create and delete events (events with booking history cannot be deleted)
- Register attendees with unique email addresses
- Create and cancel bookings
- Regular, Student (20% discount), and VIP (50% surcharge) ticket prices
- Simulated Cash, Card, and Mobile Wallet selection; no actual payment is processed
- Record expenses and view estimated balance

## Important

This is a class/demo application, not a production ticketing or payment system. The SQLite database is stored with the app and may reset or behave as temporary storage on hosted deployments. Do not enter sensitive or real payment information. For durable multi-user production data, use a managed database and appropriate authentication.
