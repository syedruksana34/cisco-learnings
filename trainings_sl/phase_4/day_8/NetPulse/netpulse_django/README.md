# NetPulse Django - Network Device Monitoring

A Django implementation of the NetPulse network device monitoring application. This project demonstrates Django fundamentals including models, migrations, Django Admin CRUD, server-rendered templates, and ORM-backed queries.

## Project Structure

- **Django Project**: `netpulse_django/` - Main project configuration, settings, URL routing
- **Django App**: `devices/` - Device inventory management app
  - `models.py` - Device ORM model with choices
  - `admin.py` - Django Admin CRUD interface
  - `views.py` - Request handlers (dashboard, inventory, filters)
  - `urls.py` - URL routing
  - `templates/` - Server-rendered HTML templates
  - `management/commands/` - Custom Django commands (seed data)
  - `tests.py` - Unit and integration tests

## Project vs App

- **Project** (`netpulse_django`): Container for settings, root URL dispatcher, middleware, and multiple apps
- **App** (`devices`): Reusable, self-contained module focused on device inventory (models, views, templates, tests)

## Setup Instructions

### 1. Environment Setup (Linux/Mac)

```bash
# Create virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Environment Setup (Windows PowerShell)

```powershell
# Create virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# Install dependencies
pip install -r requirements.txt
```

### 3. Database Initialization

```bash
# Create database migrations from model changes
python manage.py makemigrations devices

# Apply migrations to SQLite database
python manage.py migrate

# Verify setup
python manage.py check
```

### 4. Create Superuser for Django Admin

```bash
python manage.py createsuperuser
# Follow interactive prompts for username, email, and password
# Do NOT hardcode or commit credentials
```

### 5. Run Development Server

```bash
# Default port 8000
python manage.py runserver

# Or specify a custom port (e.g., 8085)
python manage.py runserver 127.0.0.1:8085
```

Access the application:
- **Dashboard**: http://127.0.0.1:8085/
- **Inventory**: http://127.0.0.1:8085/devices/
- **Django Admin**: http://127.0.0.1:8085/admin/

## Device Model

The Device model represents network devices with the following fields:

| Field | Type | Constraints |
|-------|------|-------------|
| `device_id` | CharField(20) | Unique, primary identifier |
| `device_name` | CharField(100) | Display name |
| `device_type` | CharField(20) | Choices: Router, Switch, Server |
| `ip_address` | GenericIPAddressField | Valid IPv4/IPv6 |
| `status` | CharField(10) | Choices: Online, Offline (default: Online) |
| `location` | CharField(100) | Physical location |
| `created_at` | DateTimeField | Auto-set on creation |

### Device Type Choices
- **Router**: Network routing devices
- **Switch**: Layer 2/3 switching devices
- **Server**: Compute/application servers

### Status Choices
- **Online**: Device is operational
- **Offline**: Device is down or unreachable

## Django Admin Interface

Access the Device admin at http://127.0.0.1:8085/admin/devices/device/

### CRUD Operations
- **Create**: Click "Add Device" button
- **Read**: View device list with filters and search
- **Update**: Click device ID to edit
- **Delete**: Select device and use delete action

### Admin Features
- **List Display**: Shows device_id, device_name, device_type, ip_address, status, location
- **Search**: Query by device_id, device_name, ip_address
- **Filters**: Filter by device_type, status
- **Ordering**: Default sorted by device_id

## Django ORM - Query Examples

```bash
# Launch Django shell
python manage.py shell

# Import model
from devices.models import Device

# All devices
Device.objects.all()

# Count devices
Device.objects.count()

# Filter by status
Device.objects.filter(status='Online')
Device.objects.filter(status='Offline')

# Filter by type
Device.objects.filter(device_type='Router')
Device.objects.filter(device_type='Switch')
Device.objects.filter(device_type='Server')

# Filter by location
Device.objects.filter(location='Chennai')
Device.objects.filter(location='Bengaluru')

# Complex query: Online routers in Chennai
Device.objects.filter(status='Online', device_type='Router', location='Chennai')

# Search by name (case-insensitive)
Device.objects.filter(device_name__icontains='core')

# Count by status
online_count = Device.objects.filter(status='Online').count()
offline_count = Device.objects.filter(status='Offline').count()

# Distinct locations
locations = Device.objects.values_list('location', flat=True).distinct()

# Order by device_id
Device.objects.order_by('device_id')

# Order by created_at (newest first)
Device.objects.order_by('-created_at')

# Get a single device
device = Device.objects.get(device_id='RTR-001')
print(device.device_name, device.ip_address)

# Update a device
device = Device.objects.get(device_id='RTR-001')
device.status = 'Offline'
device.save()

# Delete a device
Device.objects.filter(device_id='RTR-001').delete()
```

## ORM to SQL Mapping

Django ORM automatically converts Python queries to SQL:

```python
# ORM Query
Device.objects.filter(status='Online', device_type='Router')

# Equivalent SQL
SELECT * FROM devices_device 
WHERE status = 'Online' AND device_type = 'Router'
```

## Migration Workflow

### Create Migration

When you modify models.py:
```bash
python manage.py makemigrations devices
# Creates devices/migrations/0002_*.py file
```

### View Pending Migrations

```bash
python manage.py showmigrations devices
# Shows [X] applied, [ ] pending migrations
```

### Apply Migrations

```bash
python manage.py migrate
# Applies all pending migrations to database
```

### Dry-Run (Preview Changes)

```bash
python manage.py makemigrations --dry-run
```

### Check Migration Status

```bash
python manage.py showmigrations devices
```

## Testing

Run all device app tests:

```bash
python manage.py test devices -v 2
```

### Test Coverage

- **Model Tests**: Device creation, uniqueness, defaults, string representation
- **Admin Tests**: Registration, list_display, filters, search fields
- **Dashboard Tests**: Card totals, filters, empty state
- **Inventory Tests**: Table display, search functionality, pagination
- **Seed Tests**: Idempotency, record preservation, count accuracy

### Test Output Example

```
Running 9 tests...
test_device_creation ✓
test_device_id_unique ✓
test_device_str_representation ✓
test_device_default_status ✓
test_device_created_at_auto_set ✓
test_device_admin_registered ✓
test_list_display_fields ✓
test_list_filter_fields ✓
test_search_fields ✓
------
Ran 9 tests in 0.006s
OK
```

## MTV Request Flow

NetPulse follows Django's Model-Template-View (MTV) architecture:

```
1. Browser Request
   └─→ http://127.0.0.1:8085/devices/

2. URL Dispatcher (urls.py)
   └─→ Matches URL pattern to view function

3. View (views.py)
   └─→ Processes request
   └─→ Queries ORM for data

4. Model & ORM (models.py)
   └─→ Executes SQL on SQLite database
   └─→ Returns Device objects

5. Template Rendering (templates/*.html)
   └─→ Renders HTML with context data
   └─→ Applies CSS styling

6. Response
   └─→ Browser displays rendered page
```

## Seed Data

### Generate 15 Test Devices

```bash
python manage.py seed_devices
```

Expected output on fresh database:
- 15 total devices (5 Router, 5 Switch, 5 Server)
- 11 Online, 4 Offline
- 5 locations (Chennai, Bengaluru, Hyderabad, Coimbatore, Mumbai)

### Idempotent Seeding

Run seed command multiple times safely:
```bash
python manage.py seed_devices
# Output: "Created 0 new devices, 15 existing devices, 15 total"
```

Seed command uses `get_or_create()` to prevent duplicates and preserve learner records.

## Database

- **Engine**: SQLite3 (db.sqlite3)
- **Location**: Project root
- **Migrations**: devices/migrations/
- **Admin**: Django built-in admin interface

## Project Statistics

- **Models**: 1 (Device)
- **Admin Classes**: 1 (DeviceAdmin)
- **Views**: 2 (dashboard, inventory)
- **Templates**: 3 (base, dashboard, inventory)
- **Test Cases**: 9 model/admin + dashboard/inventory/seed tests
- **Seed Records**: 15 predefined network devices

## Limitations & Design Decisions

1. **No FastAPI/REST API**: Server-rendered Django templates only
2. **No React Frontend**: Plain CSS responsive design
3. **No External APIs**: Self-contained SQLite database
4. **No Docker**: Local development setup
5. **No Microservices**: Single Django app architecture
6. **Learning Focused**: Demonstrates Django fundamentals, not production patterns

## Verification Checklist

Before submission, verify:

- [ ] Django project structure: `manage.py` at workspace root
- [ ] `devices` app registered in INSTALLED_APPS
- [ ] Device model with correct fields and choices
- [ ] Migrations created and applied successfully
- [ ] Django Admin displays Devices with CRUD controls
- [ ] All 9 model/admin tests pass
- [ ] Superuser created interactively (not hardcoded)
- [ ] Dashboard displays correct totals
- [ ] Inventory table shows all devices
- [ ] Search/filter functionality works
- [ ] "Add Device" links to Django Admin
- [ ] 15 seed devices created correctly
- [ ] Seed command runs idempotently
- [ ] All dashboard/inventory tests pass

## Next Steps (Capstone Prompts)

1. **Prompt 1 (Complete)**: Django backend, Device model, Admin CRUD
2. **Prompt 2 (Next)**: Django templates, dashboard, inventory, filters
3. **Prompt 3 (Final)**: Seed data, ORM examples, final verification

## Documentation References

- [Django Models](https://docs.djangoproject.com/en/5.0/topics/db/models/)
- [Django Admin](https://docs.djangoproject.com/en/5.0/ref/contrib/admin/)
- [Django ORM QuerySet API](https://docs.djangoproject.com/en/5.0/ref/models/querysets/)
- [Django Migrations](https://docs.djangoproject.com/en/5.0/topics/migrations/)
- [Django Testing](https://docs.djangoproject.com/en/5.0/topics/testing/)
- [Django URL Dispatcher](https://docs.djangoproject.com/en/5.0/topics/http/urls/)
- [Django Templates](https://docs.djangoproject.com/en/5.0/topics/templates/)

## Author Notes

This project is part of the CISCO Learning Network Capstone - Hands-on 8: NetPulse Django Fundamentals. It demonstrates core Django concepts suitable for intermediate Python developers learning web frameworks.

**Key Takeaways**:
- Project structure: projects contain apps
- ORM: Python objects ↔ database rows
- Admin: Automatic CRUD interface
- Migrations: Version control for schema
- Tests: Verify model behavior and admin setup
- MTV: Request → URL → View → Model → Template → Response
