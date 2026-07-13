from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timezone

db = SQLAlchemy()


class User(db.Model):
    """
    A single table holds Admin / Trek Staff / Trekker.
    The `role` column tells them apart: 'admin', 'staff', or 'trekker'.
    """
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)  # stored as a hash, never plain text
    role = db.Column(db.String(20), nullable=False)       # 'admin' / 'staff' / 'trekker'
    contact = db.Column(db.String(100))                   # phone/email, used by Staff Profile & Trekker profile

    # Trek Staff must be approved by Admin before they can log in.
    # (Admin and Trekker accounts are approved automatically.)
    is_approved = db.Column(db.Boolean, default=False)

    # Admin can blacklist/deactivate a user or staff member.
    is_blacklisted = db.Column(db.Boolean, default=False)

    # One trekker -> many bookings
    bookings = db.relationship('Booking', backref='user', lazy=True)

    # One staff member -> many assigned treks (Trek Staff <-> Trek relationship)
    assigned_treks = db.relationship('Trek', backref='staff', lazy=True)


class Trek(db.Model):
    """
    A trekking trip. Admin creates it, Admin assigns a Trek Staff member to it,
    and Trekkers can book a seat on it once it is 'Open'.
    """
    __tablename__ = 'treks'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    location = db.Column(db.String(100), nullable=False)
    difficulty = db.Column(db.String(20), nullable=False)   # Easy / Moderate / Hard
    duration_days = db.Column(db.Integer, nullable=False)

    total_slots = db.Column(db.Integer, nullable=False)      # total seats when created
    available_slots = db.Column(db.Integer, nullable=False)  # seats still free right now

    # Which staff member looks after this trek (nullable until Admin assigns one)
    assigned_staff_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)

    # Pending -> just created, no staff yet
    # Open    -> trekkers can book
    # Closed  -> staff/admin closed bookings (e.g. full or trip cancelled)
    # Ongoing -> the trek has started
    # Completed -> the trek has finished
    status = db.Column(db.String(20), default='Pending')

    # One trek -> many bookings (Trek <-> Booking relationship)
    bookings = db.relationship('Booking', backref='trek', lazy=True)


class Booking(db.Model):
    """
    A record of one trekker booking one trek.
    (User <-> Booking relationship is the `user_id` foreign key + backref above.)
    """
    __tablename__ = 'bookings'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    trek_id = db.Column(db.Integer, db.ForeignKey('treks.id'), nullable=False)
    booking_date = db.Column(db.DateTime, default=datetime.now(timezone.utc))

    # Booked -> active booking
    # Cancelled -> trekker cancelled it
    # Completed -> trek finished, booking counted as done
    booking_status = db.Column(db.String(20), default='Booked')

    # no real payment gateway is required for this
    # so this field just records the status for record-keeping.
    payment_status = db.Column(db.String(20), default='Pending')  # Pending / Paid
