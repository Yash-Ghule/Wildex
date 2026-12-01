from app import app, db, User, bcrypt

with app.app_context():
    # Check if admin exists
    user = User.query.filter_by(username='admin').first()
    if not user:
        # Create Admin
        hashed_pw = bcrypt.generate_password_hash('admin123').decode('utf-8')
        admin = User(username='admin', password=hashed_pw, role='admin')
        db.session.add(admin)
        db.session.commit()
        print("✅ Admin user created! (Username: admin, Password: admin123)")
    else:
        print("⚠️ Admin user already exists.")