# UniFi Captive Portal

A complete external captive portal solution for UniFi systems built with Flask, MySQL, and Docker.

## Features

- **User Authentication**: Email-based login system
- **UniFi Integration**: Automatic guest authorization via UniFi Controller API
- **Session Management**: Secure session handling with expiration
- **Admin Panel**: View collected user data and statistics
- **Responsive Design**: Modern UI with Tailwind CSS and Alpine.js
- **Docker Ready**: Complete containerized deployment

## Quick Start

1. **Clone and setup**:
   ```bash
   git clone <repository-url>
   cd unifi-captive-portal
   cp env.example .env
   ```

2. **Configure UniFi settings** in `.env`:
   ```env
   UNIFI_CONTROLLER_URL=https://your-controller-ip:8443
   UNIFI_USERNAME=your-username
   UNIFI_PASSWORD=your-password
   UNIFI_SITE=your-site-name
   ```

3. **Deploy with Docker**:
   ```bash
   docker-compose up -d
   ```

4. **Access the portal**:
   - Portal: `http://your-server-ip:5000`
   - Admin: `http://your-server-ip:5000/admin`

## Configuration

### UniFi Controller Setup

1. Enable "External Portal Server" in your UniFi Controller
2. Set the portal URL to: `http://your-server-ip:5000`
3. Configure guest network settings
4. Ensure API access is enabled

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `UNIFI_CONTROLLER_URL` | UniFi Controller URL | `https://192.168.1.1:8443` |
| `UNIFI_USERNAME` | Controller username | `admin` |
| `UNIFI_PASSWORD` | Controller password | `password` |
| `UNIFI_SITE` | Site name | `default` |
| `SESSION_DURATION_HOURS` | Session duration | `8` |
| `GUEST_AUTHORIZATION_MINUTES` | Guest access duration | `480` |

## API Endpoints

- `GET /` - Main portal login page
- `POST /authenticate` - Handle email submission
- `GET /success` - Success page after authorization
- `GET /admin` - Admin panel
- `GET /api/status` - API status check

## Database Schema

### Users Table
- `id` - Primary key
- `email` - User email address
- `mac_address` - Device MAC address
- `ip_address` - Device IP address
- `created_at` - Registration timestamp
- `authorized_at` - Authorization timestamp
- `is_authorized` - Authorization status
- `session_id` - Active session ID

### Sessions Table
- `id` - Primary key
- `session_id` - Unique session identifier
- `user_id` - Foreign key to users
- `created_at` - Session creation time
- `expires_at` - Session expiration time
- `is_active` - Session status

## Development

1. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Run locally**:
   ```bash
   python run.py
   ```

3. **Database migrations**:
   ```bash
   flask db init
   flask db migrate -m "Initial migration"
   flask db upgrade
   ```

## Docker Commands

### Building and Running

1. **Build the Docker image**:
   ```bash
   docker build -t unifi-captive-portal .
   ```

2. **Run with Docker Compose** (Recommended):
   ```bash
   # Start all services
   docker-compose up -d
   
   # View logs
   docker-compose logs -f
   
   # Stop services
   docker-compose down
   ```

3. **Run standalone container**:
   ```bash
   docker run -d \
     --name unifi-portal \
     -p 5000:5000 \
     -e UNIFI_CONTROLLER_URL=https://your-controller-ip:8443 \
     -e UNIFI_USERNAME=your-username \
     -e UNIFI_PASSWORD=your-password \
     -e UNIFI_SITE=your-site-name \
     unifi-captive-portal
   ```

### Management Commands

1. **View running containers**:
   ```bash
   docker ps
   ```

2. **Check container logs**:
   ```bash
   # For Docker Compose
   docker-compose logs unifi-portal
   
   # For standalone container
   docker logs unifi-portal
   ```

3. **Execute commands inside container**:
   ```bash
   # Access container shell
   docker exec -it unifi-portal /bin/bash
   
   # Run database migrations
   docker exec unifi-portal flask db upgrade
   ```

4. **Update and restart**:
   ```bash
   # Pull latest changes and rebuild
   git pull
   docker-compose down
   docker-compose build --no-cache
   docker-compose up -d
   ```

### Database Operations

1. **Backup database**:
   ```bash
   docker exec mysql-container mysqldump -u root -p unifi_portal > backup.sql
   ```

2. **Restore database**:
   ```bash
   docker exec -i mysql-container mysql -u root -p unifi_portal < backup.sql
   ```

3. **Access MySQL shell**:
   ```bash
   docker exec -it mysql-container mysql -u root -p
   ```

### Cleanup Commands

1. **Remove containers and volumes**:
   ```bash
   docker-compose down -v
   ```

2. **Remove all related Docker resources**:
   ```bash
   docker-compose down -v --rmi all
   docker system prune -f
   ```

3. **Clean up unused Docker resources**:
   ```bash
   docker system prune -a
   docker volume prune
   ```