#!/bin/bash
# NetPulse Django - Verification Script

echo "=================================="
echo "NetPulse Django Verification"
echo "=================================="
echo ""

# Activate virtual environment
source .venv/bin/activate

echo "✓ Virtual environment activated"
echo ""

# 1. Check Django configuration
echo "1. Django Configuration Check"
echo "------------------------------"
python manage.py check
echo ""

# 2. Show migration status
echo "2. Migration Status"
echo "------------------------------"
python manage.py showmigrations devices
echo ""

# 3. Run database reset and seed
echo "3. Reset Database and Seed Data"
echo "------------------------------"
rm -f db.sqlite3
python manage.py migrate --no-input > /dev/null 2>&1
echo "Database reset and migrated"
echo ""

# 4. Run seed command (first run)
echo "4. First Seed Run"
echo "------------------------------"
python manage.py seed_devices
echo ""

# 5. Run seed command (second run - test idempotency)
echo "5. Second Seed Run (Test Idempotency)"
echo "------------------------------"
python manage.py seed_devices
echo ""

# 6. Show device statistics
echo "6. Device Statistics"
echo "------------------------------"
python manage.py shell << EOF
from devices.models import Device
total = Device.objects.count()
online = Device.objects.filter(status='Online').count()
offline = Device.objects.filter(status='Offline').count()
locations = Device.objects.values('location').distinct().count()
routers = Device.objects.filter(device_type='Router').count()
switches = Device.objects.filter(device_type='Switch').count()
servers = Device.objects.filter(device_type='Server').count()

print(f"Total Devices: {total}")
print(f"  Online: {online}")
print(f"  Offline: {offline}")
print(f"  Locations: {locations}")
print(f"Device Types:")
print(f"  Routers: {routers}")
print(f"  Switches: {switches}")
print(f"  Servers: {servers}")
EOF
echo ""

# 7. Run all tests
echo "7. Running Test Suite"
echo "------------------------------"
python manage.py test devices --no-input -v 0 2>&1 | tail -3
echo ""

# 8. Show final statistics
echo "8. Final Database Check"
echo "------------------------------"
python manage.py shell << EOF
from devices.models import Device
devices = Device.objects.all()
print(f"Total records in database: {devices.count()}")
print(f"First device: {devices.first()}")
print(f"Last device: {devices.last()}")
EOF
echo ""

echo "=================================="
echo "Verification Complete!"
echo "=================================="
echo ""
echo "Next Steps:"
echo "1. Create superuser: python manage.py createsuperuser"
echo "2. Start dev server: python manage.py runserver 127.0.0.1:8085"
echo "3. Visit dashboard: http://127.0.0.1:8085/"
echo "4. Visit inventory: http://127.0.0.1:8085/devices/"
echo "5. Visit admin: http://127.0.0.1:8085/admin/"
echo ""
