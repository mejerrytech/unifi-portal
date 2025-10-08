from app import db
from datetime import datetime

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    mac_address = db.Column(db.String(17), nullable=True)
    ip_address = db.Column(db.String(45), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    authorized_at = db.Column(db.DateTime, nullable=True)
    is_authorized = db.Column(db.Boolean, default=False)
    session_id = db.Column(db.String(100), nullable=True)
    
    # Relationship to sessions
    sessions = db.relationship('Session', backref='user', lazy=True)
    
    def __repr__(self):
        return f'<User {self.email}>'

class Session(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.String(100), unique=True, nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    expires_at = db.Column(db.DateTime, nullable=False)
    is_active = db.Column(db.Boolean, default=True)
    
    def __repr__(self):
        return f'<Session {self.session_id}>'
