from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from app import db
from app.models import User, Session
from datetime import datetime, timedelta
import requests
import os
import secrets
import logging
import urllib3
import time


urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

main = Blueprint('main', __name__)


@main.app_template_filter('timestamp_to_date')
def timestamp_to_date(timestamp):
    if not timestamp:
        return '-'
    try:
        dt = datetime.fromtimestamp(int(timestamp))
        return dt.strftime('%Y-%m-%d %H:%M:%S')
    except (ValueError, TypeError):
        return '-'

@main.app_template_global('now')
def now():
    """Return current Unix timestamp"""
    return int(time.time())

UNIFI_CONTROLLER_URL = os.environ.get('UNIFI_CONTROLLER_URL',"https://unifi:8443")
UNIFI_USERNAME = os.environ.get('UNIFI_USERNAME',"")
UNIFI_PASSWORD = os.environ.get("UNIFI_PASSWORD","")
UNIFI_SITE_ID = "default"
UNIFI_VERIFY_SSL = False
UNIFI_SITE = os.environ.get('UNIFI_SITE', 'default')

print("checking all variables", UNIFI_CONTROLLER_URL, UNIFI_USERNAME, UNIFI_PASSWORD, flush=True)

# Enable debug mode for UniFi
UNIFI_DEBUG = os.environ.get('UNIFI_DEBUG', 'false').lower() == 'true'

def authenticate_with_unifi():
    """Authenticate with UniFi Controller and return session cookie"""
    try:
        if UNIFI_DEBUG:
            logging.info(f"Attempting to connect to UniFi Controller at {UNIFI_CONTROLLER_URL}")
        
        session = requests.Session()
        session.verify = False  # Disable SSL verification for self-signed certs
        session.timeout = 10  # Set timeout to 10 seconds
        
        # First, try to reach the controller
        try:
            test_response = session.get(f"{UNIFI_CONTROLLER_URL}/", timeout=5)
            if UNIFI_DEBUG:
                logging.info(f"Controller reachable, status: {test_response.status_code}")
        except requests.exceptions.RequestException as e:
            logging.error(f"UniFi Controller not reachable: {str(e)}")
            return None
        
        # Try different login endpoints (UniFi OS vs Classic)
        login_endpoints = [
            f"{UNIFI_CONTROLLER_URL}/api/auth/login",  # UniFi OS
            f"{UNIFI_CONTROLLER_URL}/api/login"        # Classic Controller
        ]
        
        login_data = {
            'username': UNIFI_USERNAME,
            'password': UNIFI_PASSWORD
        }
        
        for endpoint in login_endpoints:
            try:
                if UNIFI_DEBUG:
                    logging.info(f"Trying login endpoint: {endpoint}")
                
                response = session.post(endpoint, json=login_data, timeout=10)
                
                if response.status_code == 200:
                    if UNIFI_DEBUG:
                        logging.info(f"Successfully authenticated with UniFi Controller via {endpoint}")
                    return session
                else:
                    if UNIFI_DEBUG:
                        logging.warning(f"Authentication failed at {endpoint}: {response.status_code} - {response.text}")
            except requests.exceptions.RequestException as e:
                if UNIFI_DEBUG:
                    logging.warning(f"Failed to connect to {endpoint}: {str(e)}")
                continue
        
        logging.error("Failed to authenticate with UniFi Controller on all endpoints")
        return None
        
    except Exception as e:
        logging.error(f"UniFi authentication error: {str(e)}")
        return None

def authorize_guest(session, mac_address, minutes=480):
    """Authorize guest device in UniFi Controller"""
    try:
        if UNIFI_DEBUG:
            logging.info(f"Authorizing guest {mac_address} for {minutes} minutes")
        
        # Try different authorization endpoints
        auth_endpoints = [
            f"{UNIFI_CONTROLLER_URL}/proxy/network/api/s/{UNIFI_SITE}/cmd/stamgr",  # UniFi OS
            f"{UNIFI_CONTROLLER_URL}/api/s/{UNIFI_SITE}/cmd/stamgr"                 # Classic Controller
        ]
        
        auth_data = {
            'cmd': 'authorize-guest',
            'mac': mac_address.lower(),  # Ensure MAC is lowercase
            'minutes': minutes
        }
        
        for endpoint in auth_endpoints:
            try:
                if UNIFI_DEBUG:
                    logging.info(f"Trying authorization endpoint: {endpoint}")
                
                response = session.post(endpoint, json=auth_data, timeout=10)
                
                if response.status_code == 200:
                    response_data = response.json()
                    if UNIFI_DEBUG:
                        logging.info(f"Authorization response: {response_data}")
                    
                    # Check if the response indicates success
                    if 'meta' in response_data and response_data['meta'].get('rc') == 'ok':
                        logging.info(f"Successfully authorized guest {mac_address}")
                        return True
                    else:
                        logging.warning(f"Authorization may have failed: {response_data}")
                        
                else:
                    if UNIFI_DEBUG:
                        logging.warning(f"Authorization failed at {endpoint}: {response.status_code} - {response.text}")
            except requests.exceptions.RequestException as e:
                if UNIFI_DEBUG:
                    logging.warning(f"Failed to connect to {endpoint}: {str(e)}")
                continue
        
        logging.error(f"Failed to authorize guest {mac_address} on all endpoints")
        return False
        
    except Exception as e:
        logging.error(f"Guest authorization error: {str(e)}")
        return False

@main.route('/')
def login():
    print("hello checking login route", flush=True)
    logging.info("Login route accessed")
    """Main portal login page"""
    return render_template('login.html')


  


def unifi_login():
    print("checking route of unifi login", UNIFI_CONTROLLER_URL, flush=True)
    logging.info(f"Attempting UniFi login to {UNIFI_CONTROLLER_URL}")
    login_url = f"{UNIFI_CONTROLLER_URL}/api/login"
    login_data = {
        "username": UNIFI_USERNAME,
        "password": UNIFI_PASSWORD,
    }
    session = requests.Session()
    # UniFi API expects JSON login but some older versions use form-data or x-www-form-urlencoded
    # Adjust headers as needed:
    session.headers.update({'Content-Type': 'application/json'})

    resp = session.post(login_url, json=login_data, verify=UNIFI_VERIFY_SSL)
    if resp.status_code == 200 and resp.json().get('meta', {}).get('rc') == 'ok':
        print("login successful", resp.json(), flush=True)
        logging.info("Successfully logged into UniFi Controller")
        return session
    else:
        logging.error(f"Failed to login to UniFi Controller: {resp.text}")
        return None


def unifi_guest_authorize(session, mac, duration=3600):
    """
    Authorize guest by MAC address.
    duration: time in seconds the guest is allowed (default 1 hour)
    """
    authorize_url = f"{UNIFI_CONTROLLER_URL}/api/s/{UNIFI_SITE_ID}/cmd/stamgr"
    data = {
        "cmd": "authorize-guest",
        "mac": mac,
        "minutes": duration // 60  # UniFi API takes minutes
    }

    resp = session.post(authorize_url, json=data, verify=UNIFI_VERIFY_SSL)
    if resp.status_code == 200 and resp.json().get('meta', {}).get('rc') == 'ok':
        print("hello this is demo", resp.json())
        logging.info(f"Successfully authorized guest with MAC: {mac}")
        return True
    else:
        logging.error(f"Failed to authorize guest: {resp.text}")
        return False
    
@main.route('/authenticate', methods=['POST'])
def authenticate():
    email = request.form.get('email', '').strip().lower()
    mac_address = request.form.get('mac', '').strip()
    
    print(f"Authentication attempt - Email: {email}, MAC: {mac_address}", flush=True)
    logging.info(f"Authentication attempt - Email: {email}, MAC: {mac_address}")
    
    if not email or '@' not in email:
        flash('Please enter a valid email address', 'error')
        return redirect(url_for('main.login'))
    
    # Validate MAC address if provided
    if mac_address:
        import re
        mac_pattern = r'^([0-9A-Fa-f]{2}[:-]){5}([0-9A-Fa-f]{2})$'
        if not re.match(mac_pattern, mac_address):
            flash('Invalid MAC address format', 'error')
            return redirect(url_for('main.login'))
    
    user = User.query.filter_by(email=email).first()
    if not user:
        user = User(email=email, mac_address=mac_address, ip_address=request.remote_addr)
        db.session.add(user)
        db.session.commit()
        logging.info(f"Created new user: {email}")
    
    session_id = secrets.token_urlsafe(32)
    expires_at = datetime.utcnow() + timedelta(hours=8)
    session = Session(session_id=session_id, user_id=user.id, expires_at=expires_at)
    db.session.add(session)
    db.session.commit()
    print("hello checking session id", session_id, flush=True)
    logging.info(f"Created session with ID: {session_id}")
    
    # Try UniFi authentication only if MAC address is provided
    unifi_success = False
    if mac_address:
        try:
            # UniFi API login
            unifi_session = unifi_login()
            if unifi_session:
                # Authorize guest
                unifi_success = unifi_guest_authorize(unifi_session, mac_address)
                if unifi_success:
                    logging.info(f"Successfully authorized {mac_address} on UniFi network")
                else:
                    logging.warning(f"Failed to authorize {mac_address} on UniFi network")
                    flash('Failed to authorize guest on UniFi Network', 'error')
                    return redirect(url_for('main.login'))
            else:
                logging.warning("Unable to authenticate with UniFi Controller")
                flash('Unable to authenticate with UniFi Controller', 'error')
                return redirect(url_for('main.login'))
        except Exception as e:
            logging.error(f"UniFi authorization error: {str(e)}")
            flash(f'UniFi authorization error: {str(e)}', 'error')
            return redirect(url_for('main.login'))
    else:
        logging.warning("No MAC address provided - skipping UniFi authorization")
        flash('No MAC address detected for WiFi authorization', 'warning')
        return redirect(url_for('main.login'))
    
    # Only reach here if UniFi authorization was successful
    # Update user authorization status
    user.is_authorized = True
    user.authorized_at = datetime.utcnow()
    user.session_id = session_id
    db.session.commit()
    
    flash('Successfully authenticated and authorized on WiFi network!', 'success')
    return redirect(url_for('main.success', session_id=session_id))

@main.route('/success')
def success():
    """Success page after authorization"""
    session_id = request.args.get('session_id')
    if not session_id:
        return redirect(url_for('main.login'))
    
    session = Session.query.filter_by(session_id=session_id, is_active=True).first()
    # print("hello checking session", session)
    if not session or session.expires_at < datetime.utcnow():
        flash('Session expired or invalid', 'error')
        return redirect(url_for('main.login'))
    
    # Get user from session
    user = User.query.get(session.user_id)
    if not user:
        flash('User not found', 'error')
        return redirect(url_for('main.login'))
    
    # Calculate expiry time for display
    expiry_time = None
    if user.authorized_at:
        expiry_time = (user.authorized_at + timedelta(hours=8)).strftime('%Y-%m-%d %H:%M')
    
    return render_template('success.html', user=user, expiry_time=expiry_time)

@main.route('/admin')
def admin():
    """Simple admin panel to view collected emails"""
    users = User.query.order_by(User.created_at.desc()).all()
    return render_template('admin.html', users=users)

@main.route('/admin/unifi-guests')
def admin_unifi_guests():
    """Admin page to view all authorized guests from UniFi"""
    try:
        # UniFi API login
        unifi_session = unifi_login()
        if not unifi_session:
            flash('Unable to authenticate with UniFi Controller', 'error')
            return redirect(url_for('main.login'))
        
        # Get all authorized guests
        guests_url = f"{UNIFI_CONTROLLER_URL}/api/s/{UNIFI_SITE_ID}/stat/guest"
        resp = unifi_session.get(guests_url, verify=UNIFI_VERIFY_SSL)
        
        guests_data = []
        if resp.status_code == 200:
            response_data = resp.json()
            if response_data.get('meta', {}).get('rc') == 'ok':
                guests_data = response_data.get('data', [])
                print(f"Found {len(guests_data)} authorized guests", flush=True)
                print("guest",guests_data, flush=True)
                logging.info(f"Found {len(guests_data)} authorized guests")
            else:
                flash('Failed to retrieve guest data from UniFi', 'warning')
        else:
            flash('Failed to connect to UniFi API', 'error')
            
        return render_template('admin_guests.html', guests=guests_data)
        
    except Exception as e:
        print("error in unifi guests", str(e), flush=True)
        logging.error(f"Error retrieving UniFi guests: {str(e)}")
        flash(f'Error: {str(e)}', 'error')
        return redirect(url_for('main.login'))


