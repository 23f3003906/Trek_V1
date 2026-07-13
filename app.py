from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash

from models import db, User, Trek, Booking

app = Flask(__name__)
app.secret_key = 'not-really-secret-am-i'  # only matters for production
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///trekking.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

with app.app_context():
    db.create_all()   # creates the .db file + tables the first time the app runs



# Helper: a decorator that protects a route and (optionally) checks role

def login_required(role=None):
    """
    Use like:  @login_required()          -> just needs to be logged in
               @login_required('admin')   -> must be logged in AND be an admin
    """
    def decorator(view_func):
        @wraps(view_func)
        def wrapped(*args, **kwargs):
            if 'user_id' not in session:
                flash('Please log in to continue.')
                return redirect(url_for('login'))
            if role is not None and session.get('role') != role:
                flash('You do not have access to that page.')
                return redirect(url_for('login'))
            return view_func(*args, **kwargs)
        return wrapped
    return decorator



# 1. AUTH: login / register / logout


@app.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password']

        user = User.query.filter_by(username=username).first()

        if not user or not check_password_hash(user.password, password):
            flash('Incorrect username or password.')
            return redirect(url_for('login'))

        if user.is_blacklisted:
            flash('Your account has been deactivated. Please contact the admin.')
            return redirect(url_for('login'))

        if user.role == 'staff' and not user.is_approved:
            flash('Your staff account is still waiting for admin approval.')
            return redirect(url_for('login'))

        # Save who is logged in
        session['user_id'] = user.id
        session['username'] = user.username
        session['role'] = user.role

        if user.role == 'admin':
            return redirect(url_for('admin_dashboard'))
        elif user.role == 'staff':
            return redirect(url_for('staff_dashboard'))
        else:
            return redirect(url_for('trekker_dashboard'))

    return render_template('login.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    
    """Trekkers self-register here. (Admin cannot be created this way.)
       Admin created programitically in init_db.py."""
    
    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password']
        contact = request.form.get('contact', '').strip()

        if User.query.filter_by(username=username).first():
            flash('That username is already taken.')
            return redirect(url_for('register'))

        new_user = User(
            username=username,
            password=generate_password_hash(password),
            role='trekker',
            contact=contact,
            is_approved=True,   # trekkers don't need approval
        )
        db.session.add(new_user)
        db.session.commit()
        flash('Account created! Please log in.')
        return redirect(url_for('login'))

    return render_template('register.html')


@app.route('/register/staff', methods=['GET', 'POST'])
def register_staff():
    
    """Trek Staff register here, but must wait for Admin approval to log in."""

    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password']
        contact = request.form.get('contact', '').strip()

        if User.query.filter_by(username=username).first():
            flash('That username is already taken.')
            return redirect(url_for('register_staff'))

        new_staff = User(
            username=username,
            password=generate_password_hash(password),
            role='staff',
            contact=contact,
            is_approved=False,  # Admin must approve before they can log in
        )
        db.session.add(new_staff)
        db.session.commit()
        flash('Application submitted! You can log in once an admin approves your account.')
        return redirect(url_for('login'))

    return render_template('register_staff.html')


@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.')
    return redirect(url_for('login'))



# 2. ADMIN ROUTES


@app.route('/admin/dashboard')
@login_required('admin')
def admin_dashboard():
    stats = {
        'total_treks': Trek.query.count(),
        'total_users': User.query.filter_by(role='trekker').count(),
        'total_staff': User.query.filter_by(role='staff').count(),
        'total_bookings': Booking.query.count(),
    }
    return render_template('admin_dashboard.html', stats=stats)


@app.route('/admin/treks')
@login_required('admin')
def admin_treks():
    search = request.args.get('q', '').strip()
    query = Trek.query
    if search:
        query = query.filter(Trek.name.ilike(f'%{search}%'))
    treks = query.all()
    return render_template('admin_treks.html', treks=treks, search=search)


@app.route('/admin/treks/add', methods=['GET', 'POST'])
@login_required('admin')
def admin_trek_add():
    if request.method == 'POST':
        slots = int(request.form['slots'])
        new_trek = Trek(
            name=request.form['name'].strip(),
            location=request.form['location'].strip(),
            difficulty=request.form['difficulty'],
            duration_days=int(request.form['duration']),
            total_slots=slots,
            available_slots=slots,
            status='Pending',
        )
        db.session.add(new_trek)
        db.session.commit()
        flash('Trek created. Assign a staff member and open it for booking next.')
        return redirect(url_for('admin_treks'))

    return render_template('admin_trek_form.html', trek=None, staff_list=None)


@app.route('/admin/treks/edit/<int:trek_id>', methods=['GET', 'POST'])
@login_required('admin')
def admin_trek_edit(trek_id):
    trek = Trek.query.get_or_404(trek_id)

    if request.method == 'POST':
        already_booked = trek.total_slots - trek.available_slots
        new_total = int(request.form['slots'])

        trek.name = request.form['name'].strip()
        trek.location = request.form['location'].strip()
        trek.difficulty = request.form['difficulty']
        trek.duration_days = int(request.form['duration'])
        trek.total_slots = new_total
        trek.available_slots = max(new_total - already_booked, 0)

        staff_id = request.form.get('staff_id')
        trek.assigned_staff_id = int(staff_id) if staff_id else None

        trek.status = request.form['status']

        db.session.commit()
        flash('Trek updated.')
        return redirect(url_for('admin_treks'))

    staff_list = User.query.filter_by(role='staff', is_approved=True).all()
    return render_template('admin_trek_form.html', trek=trek, staff_list=staff_list)


@app.route('/admin/treks/delete/<int:trek_id>', methods=['POST'])
@login_required('admin')
def admin_trek_delete(trek_id):
    trek = Trek.query.get_or_404(trek_id)
    db.session.delete(trek)
    db.session.commit()
    flash('Trek removed.')
    return redirect(url_for('admin_treks'))


@app.route('/admin/staff')
@login_required('admin')
def admin_staff():
    search = request.args.get('q', '').strip()
    query = User.query.filter_by(role='staff')
    if search:
        query = query.filter(User.username.ilike(f'%{search}%'))
    staff_members = query.all()
    return render_template('admin_staff.html', staff_members=staff_members, search=search)


@app.route('/admin/staff/approve/<int:user_id>', methods=['POST'])
@login_required('admin')
def admin_staff_approve(user_id):
    staff = User.query.get_or_404(user_id)
    staff.is_approved = True
    db.session.commit()
    flash(f'{staff.username} has been approved and can now log in.')
    return redirect(url_for('admin_staff'))


@app.route('/admin/staff/remove/<int:user_id>', methods=['POST'])
@login_required('admin')
def admin_staff_remove(user_id):
    staff = User.query.get_or_404(user_id)
    # unassign this staff member from any treks before deleting them
    Trek.query.filter_by(assigned_staff_id=staff.id).update({'assigned_staff_id': None})
    db.session.delete(staff)
    db.session.commit()
    flash('Staff member removed.')
    return redirect(url_for('admin_staff'))


@app.route('/admin/users')
@login_required('admin')
def admin_users():
    search = request.args.get('q', '').strip()
    query = User.query.filter_by(role='trekker')
    if search:
        query = query.filter(User.username.ilike(f'%{search}%'))
    users = query.all()
    return render_template('admin_users.html', users=users, search=search)


@app.route('/admin/users/blacklist/<int:user_id>', methods=['POST'])
@login_required('admin')
def admin_user_blacklist(user_id):
    user = User.query.get_or_404(user_id)
    user.is_blacklisted = not user.is_blacklisted
    db.session.commit()
    flash('User status updated.')
    return redirect(url_for('admin_users'))


@app.route('/admin/bookings')
@login_required('admin')
def admin_bookings():
    bookings = Booking.query.order_by(Booking.booking_date.desc()).all()
    return render_template('admin_bookings.html', bookings=bookings)



# 3. TREK STAFF ROUTES


@app.route('/staff/dashboard')
@login_required('staff')
def staff_dashboard():
    treks = Trek.query.filter_by(assigned_staff_id=session['user_id']).all()
    return render_template('staff_dashboard.html', treks=treks)


@app.route('/staff/trek/<int:trek_id>', methods=['GET', 'POST'])
@login_required('staff')
def staff_trek_manage(trek_id):
    trek = Trek.query.get_or_404(trek_id)

    # a staff member can only manage treks assigned to them
    if trek.assigned_staff_id != session['user_id']:
        flash('You are not assigned to that trek.')
        return redirect(url_for('staff_dashboard'))

    if request.method == 'POST':
        already_booked = trek.total_slots - trek.available_slots
        new_total = int(request.form['slots'])
        trek.total_slots = new_total
        trek.available_slots = max(new_total - already_booked, 0)
        trek.status = request.form['status']
        db.session.commit()

        # when a trek is marked Completed, close out its active bookings too
        if trek.status == 'Completed':
            for booking in trek.bookings:
                if booking.booking_status == 'Booked':
                    booking.booking_status = 'Completed'
            db.session.commit()

        flash('Trek updated.')
        return redirect(url_for('staff_trek_manage', trek_id=trek.id))

    participants = [b for b in trek.bookings if b.booking_status != 'Cancelled']
    return render_template('staff_trek_manage.html', trek=trek, participants=participants)



# 4. TREKKER ROUTES


@app.route('/trekker/dashboard')
@login_required('trekker')
def trekker_dashboard():
    difficulty = request.args.get('difficulty', '')
    location = request.args.get('location', '').strip()

    query = Trek.query.filter_by(status='Open')
    if difficulty:
        query = query.filter_by(difficulty=difficulty)
    if location:
        query = query.filter(Trek.location.ilike(f'%{location}%'))

    treks = query.all()
    return render_template(
        'trekker_dashboard.html', treks=treks, difficulty=difficulty, location=location
    )


@app.route('/trekker/book/<int:trek_id>', methods=['POST'])
@login_required('trekker')
def trekker_book(trek_id):
    trek = Trek.query.get_or_404(trek_id)
    user_id = session['user_id']

    if trek.status != 'Open':
        flash('This trek is not open for booking right now.')
        return redirect(url_for('trekker_dashboard'))

    if trek.available_slots <= 0:
        flash('Sorry, this trek is fully booked.')
        return redirect(url_for('trekker_dashboard'))

    already_booked = Booking.query.filter_by(
        user_id=user_id, trek_id=trek_id, booking_status='Booked'
    ).first()
    if already_booked:
        flash('You have already booked this trek.')
        return redirect(url_for('trekker_dashboard'))

    booking = Booking(user_id=user_id, trek_id=trek_id)
    trek.available_slots -= 1
    db.session.add(booking)
    db.session.commit()

    flash('Trek booked successfully!')
    return redirect(url_for('trekker_history'))


@app.route('/trekker/history')
@login_required('trekker')
def trekker_history():
    bookings = Booking.query.filter_by(
        user_id=session['user_id']
    ).order_by(Booking.booking_date.desc()).all()
    return render_template('trekker_history.html', bookings=bookings)


@app.route('/trekker/booking/<int:booking_id>/cancel', methods=['POST'])
@login_required('trekker')
def trekker_cancel(booking_id):
    booking = Booking.query.get_or_404(booking_id)

    if booking.user_id != session['user_id']:
        flash('You cannot cancel someone else\'s booking.')
        return redirect(url_for('trekker_history'))

    if booking.booking_status == 'Booked':
        booking.booking_status = 'Cancelled'
        booking.trek.available_slots += 1
        db.session.commit()
        flash('Booking cancelled.')

    return redirect(url_for('trekker_history'))


# One shared profile page for both Trek Staff and Trekkers (both roles need
# "update profile" ). Admin has no profile-editing requirement.

@app.route('/profile', methods=['GET', 'POST'])
@login_required()
def profile():
    if session.get('role') not in ('staff', 'trekker'):
        flash('There is no profile page for this account type.')
        return redirect(url_for('login'))

    user = User.query.get(session['user_id'])

    if request.method == 'POST':
        user.contact = request.form.get('contact', '').strip()
        new_password = request.form.get('password', '').strip()
        if new_password:
            user.password = generate_password_hash(new_password)
        db.session.commit()
        flash('Profile updated.')
        return redirect(url_for('profile'))

    return render_template('profile.html', user=user)


if __name__ == '__main__':
    app.run(debug=True)
