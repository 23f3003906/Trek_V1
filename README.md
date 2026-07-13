# Trekking Management Application

A Flask + SQLite web app for managing treks, trek staff, and trekker bookings.
Built for the App Dev I "Trekking Management Application" project.

## How to run it

```bash
# 1. (recommended) create a virtual environment
python -m venv venv
source venv/bin/activate        # on Windows: venv\Scripts\activate

# 2. install dependencies
pip install -r requirements.txt

# 3. create and seed the database (only run this once, or whenever you want a fresh start)
python init_db.py

# 4. start the app
python app.py
```

Then open **http://127.0.0.1:5000** in your browser.

## Test logins (created by `init_db.py`)

| Role    | Username  | Password  |
|---------|-----------|-----------|
| Admin   | admin     | admin123  |
| Staff   | staffjoy  | staff123  |
| Trekker | rahul     | trek123   |

Try registering a brand-new trekker or staff account too — staff accounts
need Admin approval (log in as `admin` and go to **Staff** to approve them)
before they can log in.

## Project structure

```
trek_app/
├── app.py            # every route (URL) in the app, grouped by role
├── models.py         # the 3 database tables: User, Trek, Booking
├── init_db.py        # creates the DB + admin account + sample data
├── requirements.txt
└── templates/        # one HTML file per page (Jinja2 + Bootstrap)
```

## How roles work

There's a single `users` table with a `role` column (`admin` / `staff` /
`trekker`). After logging in, the role is saved in the Flask `session`, and
a `login_required(role)` decorator in `app.py` protects each page.

- **Admin** is pre-created by `init_db.py` — there's no admin sign-up form.
- **Trek Staff** can register but `is_approved` starts `False`. They can't
  log in until an Admin approves them from the Staff page.
- **Trekkers** register and can log in right away.

## How trek status works

`Trek.status` moves through: `Pending → Open → Closed / Ongoing → Completed`.

- Admin creates a trek as `Pending`, then assigns a staff member and can
  open it.
- Staff can update slots and move the status between `Open`, `Closed`,
  `Ongoing`, `Completed` for the treks assigned to them.
- Trekkers can only book a trek while it is `Open` and has free slots.
- When a staff member marks a trek `Completed`, all of its active bookings
  automatically switch to `Completed` too.

## How bookings work

`Booking.booking_status` is one of `Booked / Cancelled / Completed`.
`Booking.payment_status` defaults to `Pending` (no real payment gateway is
wired up — that's outside the scope of this project, but the field is there
for future use).

- A trekker can't book the same trek twice.
- A trekker can't book a full or non-`Open` trek.
- Cancelling a booking frees up a slot again.

## Notes / possible extensions

- Passwords are hashed with Werkzeug's `generate_password_hash` — never
  stored in plain text.
- This is intentionally kept simple (one `app.py`, no blueprints, no JS
  frameworks) so it's easy to read end-to-end. If you want to extend it:
  reviews/ratings, email notifications, a real payment flow, or pagination
  on the admin tables would all be natural next steps.
