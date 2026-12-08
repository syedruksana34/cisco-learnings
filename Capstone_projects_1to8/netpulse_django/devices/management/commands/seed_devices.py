from django.core.management.base import BaseCommand

from devices.models import Device


SEED_DEVICES = [
    ('RTR-801', 'Cisco-Core-Router-01', Device.DeviceType.ROUTER, '10.80.10.11', Device.Status.ONLINE, 'Chennai'),
    ('RTR-802', 'Branch-Router-02', Device.DeviceType.ROUTER, '10.80.10.12', Device.Status.OFFLINE, 'Bengaluru'),
    ('RTR-803', 'Office-Router-03', Device.DeviceType.ROUTER, '10.80.10.13', Device.Status.ONLINE, 'Hyderabad'),
    ('RTR-804', 'Edge-Router-04', Device.DeviceType.ROUTER, '10.80.10.14', Device.Status.ONLINE, 'Coimbatore'),
    ('RTR-805', 'Lab-Router-05', Device.DeviceType.ROUTER, '10.80.10.15', Device.Status.OFFLINE, 'Mumbai'),
    ('SW-801', 'Cisco-Edge-Switch-01', Device.DeviceType.SWITCH, '10.80.20.21', Device.Status.ONLINE, 'Chennai'),
    ('SW-802', 'Floor-Switch-02', Device.DeviceType.SWITCH, '10.80.20.22', Device.Status.ONLINE, 'Bengaluru'),
    ('SW-803', 'Branch-Switch-03', Device.DeviceType.SWITCH, '10.80.20.23', Device.Status.OFFLINE, 'Hyderabad'),
    ('SW-804', 'Lab-Switch-04', Device.DeviceType.SWITCH, '10.80.20.24', Device.Status.ONLINE, 'Coimbatore'),
    ('SW-805', 'Access-Switch-05', Device.DeviceType.SWITCH, '10.80.20.25', Device.Status.ONLINE, 'Mumbai'),
    ('SRV-801', 'App-Server-01', Device.DeviceType.SERVER, '10.80.30.31', Device.Status.ONLINE, 'Chennai'),
    ('SRV-802', 'Database-Server-02', Device.DeviceType.SERVER, '10.80.30.32', Device.Status.ONLINE, 'Bengaluru'),
    ('SRV-803', 'Backup-Server-03', Device.DeviceType.SERVER, '10.80.30.33', Device.Status.OFFLINE, 'Hyderabad'),
    ('SRV-804', 'File-Server-04', Device.DeviceType.SERVER, '10.80.30.34', Device.Status.ONLINE, 'Coimbatore'),
    ('SRV-805', 'Monitoring-Server-05', Device.DeviceType.SERVER, '10.80.30.35', Device.Status.ONLINE, 'Mumbai'),
]


class Command(BaseCommand):
    help = 'Insert the repeatable 15-device NetPulse demo set without overwriting existing records.'

    def handle(self, *args, **options):
        created_count = 0
        existing_count = 0

        for device_id, name, device_type, ip_address, status, location in SEED_DEVICES:
            _, created = Device.objects.get_or_create(
                device_id=device_id,
                defaults={
                    'device_name': name,
                    'device_type': device_type,
                    'ip_address': ip_address,
                    'status': status,
                    'location': location,
                },
            )
            if created:
                created_count += 1
            else:
                existing_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f'Created {created_count}; already existed {existing_count}; '
                f'current total {Device.objects.count()}.'
            )
        )