from django.core.management.base import BaseCommand
from devices.models import Device


class Command(BaseCommand):
    help = 'Seed database with 15 predefined network devices (idempotent, does not duplicate)'
    
    def handle(self, *args, **options):
        devices_data = [
            # Routers (5)
            {
                'device_id': 'RTR-001',
                'device_name': 'Core Router Primary',
                'device_type': 'Router',
                'ip_address': '192.168.1.1',
                'status': 'Online',
                'location': 'Chennai'
            },
            {
                'device_id': 'RTR-002',
                'device_name': 'Core Router Secondary',
                'device_type': 'Router',
                'ip_address': '192.168.1.2',
                'status': 'Online',
                'location': 'Bengaluru'
            },
            {
                'device_id': 'RTR-003',
                'device_name': 'Regional Router Hyderabad',
                'device_type': 'Router',
                'ip_address': '192.168.2.1',
                'status': 'Online',
                'location': 'Hyderabad'
            },
            {
                'device_id': 'RTR-004',
                'device_name': 'Regional Router Coimbatore',
                'device_type': 'Router',
                'ip_address': '192.168.3.1',
                'status': 'Offline',
                'location': 'Coimbatore'
            },
            {
                'device_id': 'RTR-005',
                'device_name': 'Regional Router Mumbai',
                'device_type': 'Router',
                'ip_address': '192.168.4.1',
                'status': 'Online',
                'location': 'Mumbai'
            },
            # Switches (5)
            {
                'device_id': 'SWI-001',
                'device_name': 'Access Switch Chennai 1',
                'device_type': 'Switch',
                'ip_address': '192.168.1.100',
                'status': 'Online',
                'location': 'Chennai'
            },
            {
                'device_id': 'SWI-002',
                'device_name': 'Access Switch Chennai 2',
                'device_type': 'Switch',
                'ip_address': '192.168.1.101',
                'status': 'Online',
                'location': 'Chennai'
            },
            {
                'device_id': 'SWI-003',
                'device_name': 'Access Switch Bengaluru',
                'device_type': 'Switch',
                'ip_address': '192.168.2.100',
                'status': 'Offline',
                'location': 'Bengaluru'
            },
            {
                'device_id': 'SWI-004',
                'device_name': 'Access Switch Hyderabad',
                'device_type': 'Switch',
                'ip_address': '192.168.3.100',
                'status': 'Online',
                'location': 'Hyderabad'
            },
            {
                'device_id': 'SWI-005',
                'device_name': 'Access Switch Coimbatore',
                'device_type': 'Switch',
                'ip_address': '192.168.4.100',
                'status': 'Offline',
                'location': 'Coimbatore'
            },
            # Servers (5)
            {
                'device_id': 'SRV-001',
                'device_name': 'Web Server Primary',
                'device_type': 'Server',
                'ip_address': '10.0.1.1',
                'status': 'Online',
                'location': 'Chennai'
            },
            {
                'device_id': 'SRV-002',
                'device_name': 'Web Server Secondary',
                'device_type': 'Server',
                'ip_address': '10.0.1.2',
                'status': 'Online',
                'location': 'Bengaluru'
            },
            {
                'device_id': 'SRV-003',
                'device_name': 'Database Server',
                'device_type': 'Server',
                'ip_address': '10.0.2.1',
                'status': 'Offline',
                'location': 'Hyderabad'
            },
            {
                'device_id': 'SRV-004',
                'device_name': 'Application Server',
                'device_type': 'Server',
                'ip_address': '10.0.3.1',
                'status': 'Online',
                'location': 'Mumbai'
            },
            {
                'device_id': 'SRV-005',
                'device_name': 'Backup Server',
                'device_type': 'Server',
                'ip_address': '10.0.4.1',
                'status': 'Online',
                'location': 'Coimbatore'
            },
        ]
        
        created_count = 0
        existing_count = 0
        
        for device_data in devices_data:
            device, was_created = Device.objects.get_or_create(
                device_id=device_data['device_id'],
                defaults=device_data
            )
            
            if was_created:
                created_count += 1
                self.stdout.write(
                    self.style.SUCCESS(f"✓ Created: {device.device_id} - {device.device_name}")
                )
            else:
                existing_count += 1
                self.stdout.write(
                    self.style.WARNING(f"○ Existing: {device.device_id} - {device.device_name}")
                )
        
        total_count = Device.objects.count()
        
        self.stdout.write("\n" + "="*60)
        self.stdout.write(self.style.SUCCESS(f"Created {created_count} new devices"))
        self.stdout.write(self.style.WARNING(f"Found {existing_count} existing devices"))
        self.stdout.write(self.style.SUCCESS(f"Total devices in database: {total_count}"))
        self.stdout.write("="*60 + "\n")
        
        # Display device statistics
        online = Device.objects.filter(status='Online').count()
        offline = Device.objects.filter(status='Offline').count()
        locations = Device.objects.values('location').distinct().count()
        
        self.stdout.write(f"Device Status:")
        self.stdout.write(f"  Online:  {online}")
        self.stdout.write(f"  Offline: {offline}")
        self.stdout.write(f"  Locations: {locations}")
        self.stdout.write("\n")
