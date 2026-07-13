from werkzeug.security import generate_password_hash
from app import app
from models import db, User, Trek, Booking


def init():
    with app.app_context():
        db.drop_all()
        db.create_all()

        #  1. Pre-create the Admin account (no admin registration form exists) 
        admin = User(
            username='admin',
            password=generate_password_hash('admin123'),
            role='admin',
            is_approved=True,
        )

        #  2. A sample (already-approved) Trek Staff account 
        staff1 = User(
            username='steph',
            password=generate_password_hash('staff123'),
            role='staff',
            contact='9999900001',
            is_approved=True,
        )

        #  3. A sample Trekker account 
        trekker1 = User(
            username='rahini',
            password=generate_password_hash('trek123'),
            role='trekker',
            contact='9999900002',
            is_approved=True,
        )

        db.session.add_all([admin, staff1, trekker1])
        db.session.commit()

        #  4. A couple of sample treks 
        trek1 = Trek(
            name='Mullayanagiri Trek',
            location='Chikamagaluru, Karnataka',
            difficulty='Easy',
            duration_days=4,
            total_slots=20,
            available_slots=19,          # 1 seat already booked below
            assigned_staff_id=staff1.id,
            status='Open',
        )
        trek2 = Trek(
            name='Tadiandamol Trek',
            location='Kodagu, Karnataka',
            difficulty='Hard',
            duration_days=8,
            total_slots=15,
            available_slots=15,
            status='Pending',            # not assigned/opened yet
        )
        db.session.add_all([trek1, trek2])
        db.session.commit()

        #  5. One sample booking, so the history/participant pages aren't empty 
        booking1 = Booking(user_id=trekker1.id, trek_id=trek1.id)
        db.session.add(booking1)
        db.session.commit()

        print('Database created and seeded successfully!\n')
        print('Login credentials for testing:')
        print('  Admin   -> username: admin     password: admin123')
        print('  Staff   -> username: steph  password: staff123')
        print('  Trekker -> username: rahini     password: trek123')


if __name__ == '__main__':
    init()
