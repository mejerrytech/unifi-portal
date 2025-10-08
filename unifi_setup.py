#!/usr/bin/env python3
"""
UniFi Controller Discovery and Setup Tool
This script helps you find and configure your UniFi controller connection.
"""

import requests
import urllib3
import socket
import sys
from urllib.parse import urlparse

# Disable SSL warnings
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

def scan_for_unifi(ip_base="192.168.1", start=1, end=254):
    """Scan for UniFi controllers on the network"""
    print(f"Scanning {ip_base}.{start}-{end} for UniFi controllers...")
    found_controllers = []
    
    common_ports = [8443, 443, 8080, 80]
    
    for i in range(start, end + 1):
        ip = f"{ip_base}.{i}"
        print(f"\rScanning {ip}...", end="", flush=True)
        
        for port in common_ports:
            try:
                # Quick socket test first
                sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                sock.settimeout(1)
                result = sock.connect_ex((ip, port))
                sock.close()
                
                if result == 0:
                    # Port is open, test if it's UniFi
                    for protocol in ['https', 'http']:
                        try:
                            url = f"{protocol}://{ip}:{port}"
                            response = requests.get(url, timeout=3, verify=False)
                            
                            # Check for UniFi indicators
                            if ('unifi' in response.text.lower() or 
                                'ubiquiti' in response.text.lower() or
                                'UniFi' in response.text or
                                'login' in response.url.lower()):
                                
                                found_controllers.append({
                                    'url': url,
                                    'ip': ip,
                                    'port': port,
                                    'protocol': protocol,
                                    'status_code': response.status_code
                                })
                                print(f"\n✓ Found potential UniFi controller at {url}")
                                break
                                
                        except requests.exceptions.RequestException:
                            continue
                            
            except socket.error:
                continue
    
    print(f"\nScan complete. Found {len(found_controllers)} potential controllers.")
    return found_controllers

def test_unifi_login(url, username, password, site='default'):
    """Test UniFi controller login"""
    print(f"\nTesting login to {url}...")
    
    try:
        session = requests.Session()
        session.verify = False
        session.timeout = 10
        
        # Test different login endpoints
        login_endpoints = [
            f"{url}/api/auth/login",  # UniFi OS
            f"{url}/api/login"        # Classic Controller
        ]
        
        login_data = {
            'username': username,
            'password': password
        }
        
        for endpoint in login_endpoints:
            try:
                print(f"  Trying {endpoint}...")
                response = session.post(endpoint, json=login_data, timeout=10)
                
                if response.status_code == 200:
                    print(f"  ✓ Successfully authenticated at {endpoint}")
                    
                    # Test guest authorization endpoint
                    auth_endpoints = [
                        f"{url}/proxy/network/api/s/{site}/cmd/stamgr",  # UniFi OS
                        f"{url}/api/s/{site}/cmd/stamgr"                 # Classic Controller
                    ]
                    
                    for auth_endpoint in auth_endpoints:
                        try:
                            # Test with a dummy MAC address
                            test_data = {
                                'cmd': 'authorize-guest',
                                'mac': '00:00:00:00:00:00',
                                'minutes': 1
                            }
                            auth_response = session.post(auth_endpoint, json=test_data, timeout=5)
                            print(f"  Authorization endpoint {auth_endpoint}: {auth_response.status_code}")
                        except:
                            pass
                    
                    return True, endpoint
                else:
                    print(f"  ✗ Authentication failed: {response.status_code}")
                    
            except requests.exceptions.RequestException as e:
                print(f"  ✗ Connection failed: {str(e)}")
                continue
        
        return False, None
        
    except Exception as e:
        print(f"  ✗ Error: {str(e)}")
        return False, None

def main():
    print("UniFi Controller Discovery and Setup Tool")
    print("=" * 50)
    
    # Option 1: Manual URL input
    print("\nOption 1: Test a specific UniFi controller URL")
    manual_url = input("Enter UniFi controller URL (or press Enter to skip): ").strip()
    
    if manual_url:
        if not manual_url.startswith(('http://', 'https://')):
            manual_url = f"https://{manual_url}"
        
        username = input("Username (default: admin): ").strip() or "admin"
        password = input("Password: ").strip()
        site = input("Site (default: default): ").strip() or "default"
        
        success, endpoint = test_unifi_login(manual_url, username, password, site)
        
        if success:
            print(f"\n✓ Configuration successful!")
            print(f"Add these to your .env file:")
            print(f"UNIFI_CONTROLLER_URL={manual_url}")
            print(f"UNIFI_USERNAME={username}")
            print(f"UNIFI_PASSWORD={password}")
            print(f"UNIFI_SITE={site}")
            print(f"UNIFI_DEBUG=true")
            return
    
    # Option 2: Network scan
    print("\nOption 2: Scan for UniFi controllers on your network")
    scan = input("Scan network for controllers? (y/N): ").strip().lower()
    
    if scan == 'y':
        # Get network to scan
        ip_base = input("IP range to scan (default: 192.168.1): ").strip() or "192.168.1"
        
        controllers = scan_for_unifi(ip_base)
        
        if controllers:
            print(f"\nFound {len(controllers)} potential controllers:")
            for i, ctrl in enumerate(controllers):
                print(f"{i+1}. {ctrl['url']} (Status: {ctrl['status_code']})")
            
            try:
                choice = int(input("\nSelect controller to test (number): ")) - 1
                if 0 <= choice < len(controllers):
                    url = controllers[choice]['url']
                    username = input("Username (default: admin): ").strip() or "admin"
                    password = input("Password: ").strip()
                    site = input("Site (default: default): ").strip() or "default"
                    
                    success, endpoint = test_unifi_login(url, username, password, site)
                    
                    if success:
                        print(f"\n✓ Configuration successful!")
                        print(f"Add these to your .env file:")
                        print(f"UNIFI_CONTROLLER_URL={url}")
                        print(f"UNIFI_USERNAME={username}")
                        print(f"UNIFI_PASSWORD={password}")
                        print(f"UNIFI_SITE={site}")
                        print(f"UNIFI_DEBUG=true")
            except (ValueError, IndexError):
                print("Invalid selection.")
        else:
            print("No UniFi controllers found.")
    
    print("\nCommon UniFi Controller URLs:")
    print("- https://192.168.1.1:8443 (Default)")
    print("- https://unifi:8443 (Docker)")
    print("- https://controller.local:8443")
    print("- https://your-ip:8443")

if __name__ == "__main__":
    main()
