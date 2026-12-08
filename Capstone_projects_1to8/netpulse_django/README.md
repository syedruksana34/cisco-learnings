# NetPulse Django

An independent Django implementation of the NetPulse device-monitoring scenario. It does not import the FastAPI/React source or any previous NetPulse database. Django uses its own local `db.sqlite3`.

## Setup

Requires Python 3.11+.

### Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py check
python manage.py makemigrations
python manage.py migrate
```

### macOS/Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py check
python manage.py makemigrations
python manage.py migrate
```

`manage.py` is at the project root. The Django project package is `netpulse_django`; `devices` is the app. A project contains site-wide settings and URL configuration; an app owns a focused part of the site such as the Device model and inventory views.

## Admin

Create a local administrator interactively:

```bash
python manage.py createsuperuser
```

Do not put the password in source control, screenshots or chat. Start the server on the verified free port:

```bash
python manage.py runserver 127.0.0.1:8085
```

Open <http://127.0.0.1:8085/admin/> and sign in with the superuser you created. Devices supports Add, Change and Delete using the default Django Admin CRUD, plus the configured search and filters.

## Django MTV flow

A request follows **browser → URL route → view → model/ORM → SQLite → template → browser**. The project URL configuration routes `/` and `/devices/` to the `devices` app; its views query `Device` through the ORM and pass results into templates. `/admin/` remains Django Admin.

## Dashboard and inventory

- `/` shows database-backed total, online, offline and distinct-location counts. An empty database correctly shows zeros.
- `/devices/` shows the server-rendered inventory and an empty state.
- Search checks device name, ID, IP address and location. Status and type filters use the model choices and can be combined.
- Add Device links to Django Admin's device creation page. Filtering never modifies records.

## Django ORM walkthrough

Start the Django shell with `python manage.py shell`, then try:

```python
from devices.models import Device

Device.objects.all()
Device.objects.count()
Device.objects.filter(status='Online')
Device.objects.filter(device_type='Router')
Device.objects.filter(location='Chennai')
Device.objects.filter(device_name__icontains='router')
```

The ORM turns these queryset operations into SQL: `all()` selects rows, `count()` issues a `COUNT`, `filter(status='Online')` adds a `WHERE` condition, and `device_name__icontains` performs a case-insensitive substring match. Django executes the SQL against this project's SQLite database and returns `Device` model objects.

## Seed data

After checking that the independent database is the intended H8 database, run:

```bash
python manage.py seed_devices
python manage.py seed_devices
```

The command uses `get_or_create(device_id=..., defaults=...)`, reports created/existing/current counts, and never overwrites unrelated records. A fresh database has 15 devices: five of each type, 11 online, four offline, across five locations. Existing learner records remain and increase dashboard counts as expected.

## Verification

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py showmigrations devices
python manage.py test devices
```

The tests use Django's isolated test database. `db.sqlite3`, `.venv/`, `.env` and Python cache files are excluded from Git. No FastAPI, React, prior NetPulse database, DRF, Docker or external service is used in this independent Django project.

## Evidence

The `evidence_screenshots/` directory contains the seeded dashboard, filter, seed/test transcript and authenticated Admin captures. No password is included in source control or screenshots.
