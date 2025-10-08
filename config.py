import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production'
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
        'postgresql://vaven:vaven@postgres:5432/captive_portal'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # UniFi Controller Settings
    UNIFI_CONTROLLER_URL = os.environ.get('UNIFI_CONTROLLER_URL', 'https://192.168.1.1:8443')
    UNIFI_USERNAME = os.environ.get('UNIFI_USERNAME', 'admin')
    UNIFI_PASSWORD = os.environ.get('UNIFI_PASSWORD', 'password')
    UNIFI_SITE = os.environ.get('UNIFI_SITE', 'default')
    
    # Portal Settings
    SESSION_DURATION_HOURS = int(os.environ.get('SESSION_DURATION_HOURS', '8'))
    GUEST_AUTHORIZATION_MINUTES = int(os.environ.get('GUEST_AUTHORIZATION_MINUTES', '480'))
