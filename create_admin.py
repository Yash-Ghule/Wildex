"""Create an admin account.

Reads WILDEX_ADMIN_USERNAME and WILDEX_ADMIN_PASSWORD, or asks for them.
"""
import getpass
import os
import sys

from app import app, db, User, bcrypt

username = os.environ.get('WILDEX_ADMIN_USERNAME') or input('Admin username: ').strip()
password = os.environ.get('WILDEX_ADMIN_PASSWORD') or getpass.getpass('Admin password: ')

if not username or len(password) < 8:
    sys.exit('A username and a password of at least 8 characters are required.')

with app.app_context():
    db.create_all()
    if User.query.filter_by(username=username).first():
        sys.exit(f'User "{username}" already exists.')
    hashed_pw = bcrypt.generate_password_hash(password).decode('utf-8')
    db.session.add(User(username=username, password=hashed_pw, role='admin'))
    db.session.commit()
    print(f'Admin user "{username}" created.')
