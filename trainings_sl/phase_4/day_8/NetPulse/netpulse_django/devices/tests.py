from django.test import TestCase, Client
from django.contrib.admin.sites import AdminSite
from django.urls import reverse
from .models import Device
from .admin import DeviceAdmin


class DeviceModelTest(TestCase):
    """Test Device model"""
    
    def setUp(self):
        """Create a test device"""
        self.device = Device.objects.create(
            device_id='RTR-001',
            device_name='Core Router',
            device_type='Router',
            ip_address='192.168.1.1',
            status='Online',
            location='Chennai'
        )
    
    def test_device_creation(self):
        """Test device is created correctly"""
        self.assertEqual(self.device.device_name, 'Core Router')
        self.assertEqual(self.device.device_type, 'Router')
        self.assertEqual(self.device.status, 'Online')
    
    def test_device_id_unique(self):
        """Test device_id uniqueness constraint"""
        with self.assertRaises(Exception):
            Device.objects.create(
                device_id='RTR-001',
                device_name='Duplicate Router',
                device_type='Router',
                ip_address='192.168.1.2',
                location='Bengaluru'
            )
    
    def test_device_str_representation(self):
        """Test __str__ method returns readable format"""
        expected_str = "RTR-001 - Core Router (Router)"
        self.assertEqual(str(self.device), expected_str)
    
    def test_device_default_status(self):
        """Test default status is Online"""
        device = Device.objects.create(
            device_id='SWI-001',
            device_name='Access Switch',
            device_type='Switch',
            ip_address='192.168.1.100',
            location='Bengaluru'
        )
        self.assertEqual(device.status, 'Online')
    
    def test_device_created_at_auto_set(self):
        """Test created_at is automatically set"""
        self.assertIsNotNone(self.device.created_at)


class DeviceAdminTest(TestCase):
    """Test DeviceAdmin configuration"""
    
    def setUp(self):
        """Set up admin site"""
        self.site = AdminSite()
        self.device_admin = DeviceAdmin(Device, self.site)
    
    def test_device_admin_registered(self):
        """Test Device is registered in admin"""
        self.assertIsNotNone(self.device_admin)
    
    def test_list_display_fields(self):
        """Test list_display has correct fields"""
        expected_fields = ('device_id', 'device_name', 'device_type', 'ip_address', 'status', 'location')
        self.assertEqual(self.device_admin.list_display, expected_fields)
    
    def test_list_filter_fields(self):
        """Test list_filter has correct fields"""
        expected_filters = ('device_type', 'status')
        self.assertEqual(self.device_admin.list_filter, expected_filters)
    
    def test_search_fields(self):
        """Test search_fields configured correctly"""
        expected_search = ('device_id', 'device_name', 'ip_address')
        self.assertEqual(self.device_admin.search_fields, expected_search)


class DashboardViewTest(TestCase):
    """Test dashboard view and statistics"""
    
    def setUp(self):
        """Create test devices"""
        self.client = Client()
        
        # Create online devices
        for i in range(3):
            Device.objects.create(
                device_id=f'RTR-{i:03d}',
                device_name=f'Router {i}',
                device_type='Router',
                ip_address=f'192.168.1.{10+i}',
                status='Online',
                location='Chennai'
            )
        
        # Create offline devices
        Device.objects.create(
            device_id='SWI-001',
            device_name='Switch 1',
            device_type='Switch',
            ip_address='192.168.1.100',
            status='Offline',
            location='Bengaluru'
        )
        
        # Create devices in different locations
        Device.objects.create(
            device_id='SRV-001',
            device_name='Server 1',
            device_type='Server',
            ip_address='192.168.2.1',
            status='Online',
            location='Hyderabad'
        )
    
    def test_dashboard_response(self):
        """Test dashboard view returns 200"""
        response = self.client.get(reverse('devices:dashboard'))
        self.assertEqual(response.status_code, 200)
    
    def test_dashboard_template_used(self):
        """Test dashboard uses correct template"""
        response = self.client.get(reverse('devices:dashboard'))
        self.assertTemplateUsed(response, 'dashboard.html')
    
    def test_dashboard_total_devices(self):
        """Test dashboard shows correct total device count"""
        response = self.client.get(reverse('devices:dashboard'))
        self.assertEqual(response.context['total_devices'], 5)
    
    def test_dashboard_online_devices(self):
        """Test dashboard shows correct online count"""
        response = self.client.get(reverse('devices:dashboard'))
        self.assertEqual(response.context['online_devices'], 4)
    
    def test_dashboard_offline_devices(self):
        """Test dashboard shows correct offline count"""
        response = self.client.get(reverse('devices:dashboard'))
        self.assertEqual(response.context['offline_devices'], 1)
    
    def test_dashboard_distinct_locations(self):
        """Test dashboard shows correct distinct location count"""
        response = self.client.get(reverse('devices:dashboard'))
        self.assertEqual(response.context['distinct_locations'], 3)
    
    def test_dashboard_empty_database(self):
        """Test dashboard with no devices"""
        Device.objects.all().delete()
        response = self.client.get(reverse('devices:dashboard'))
        self.assertEqual(response.context['total_devices'], 0)
        self.assertEqual(response.context['online_devices'], 0)
        self.assertEqual(response.context['offline_devices'], 0)
        self.assertEqual(response.context['distinct_locations'], 0)


class InventoryViewTest(TestCase):
    """Test inventory view, filters and search"""
    
    def setUp(self):
        """Create test devices"""
        self.client = Client()
        
        self.device1 = Device.objects.create(
            device_id='RTR-001',
            device_name='Core Router',
            device_type='Router',
            ip_address='192.168.1.1',
            status='Online',
            location='Chennai'
        )
        
        self.device2 = Device.objects.create(
            device_id='SWI-001',
            device_name='Access Switch',
            device_type='Switch',
            ip_address='192.168.1.100',
            status='Offline',
            location='Bengaluru'
        )
        
        self.device3 = Device.objects.create(
            device_id='SRV-001',
            device_name='Web Server',
            device_type='Server',
            ip_address='192.168.2.1',
            status='Online',
            location='Chennai'
        )
    
    def test_inventory_response(self):
        """Test inventory view returns 200"""
        response = self.client.get(reverse('devices:inventory'))
        self.assertEqual(response.status_code, 200)
    
    def test_inventory_template_used(self):
        """Test inventory uses correct template"""
        response = self.client.get(reverse('devices:inventory'))
        self.assertTemplateUsed(response, 'inventory.html')
    
    def test_inventory_shows_all_devices(self):
        """Test inventory displays all devices"""
        response = self.client.get(reverse('devices:inventory'))
        devices = response.context['devices']
        self.assertEqual(devices.count(), 3)
    
    def test_inventory_filter_by_type(self):
        """Test filtering by device type"""
        response = self.client.get(reverse('devices:inventory'), {'device_type': 'Router'})
        devices = response.context['devices']
        self.assertEqual(devices.count(), 1)
        self.assertEqual(devices.first().device_id, 'RTR-001')
    
    def test_inventory_filter_by_status(self):
        """Test filtering by status"""
        response = self.client.get(reverse('devices:inventory'), {'status': 'Online'})
        devices = response.context['devices']
        self.assertEqual(devices.count(), 2)
        for device in devices:
            self.assertEqual(device.status, 'Online')
    
    def test_inventory_filter_offline_status(self):
        """Test filtering by offline status"""
        response = self.client.get(reverse('devices:inventory'), {'status': 'Offline'})
        devices = response.context['devices']
        self.assertEqual(devices.count(), 1)
        self.assertEqual(devices.first().device_id, 'SWI-001')
    
    def test_inventory_search_by_id(self):
        """Test search by device ID"""
        response = self.client.get(reverse('devices:inventory'), {'search': 'RTR-001'})
        devices = response.context['devices']
        self.assertEqual(devices.count(), 1)
        self.assertEqual(devices.first().device_id, 'RTR-001')
    
    def test_inventory_search_by_name(self):
        """Test search by device name"""
        response = self.client.get(reverse('devices:inventory'), {'search': 'Server'})
        devices = response.context['devices']
        self.assertEqual(devices.count(), 1)
        self.assertEqual(devices.first().device_name, 'Web Server')
    
    def test_inventory_search_by_ip(self):
        """Test search by IP address"""
        response = self.client.get(reverse('devices:inventory'), {'search': '192.168.1'})
        devices = response.context['devices']
        self.assertEqual(devices.count(), 2)
    
    def test_inventory_search_by_location(self):
        """Test search by location"""
        response = self.client.get(reverse('devices:inventory'), {'search': 'Chennai'})
        devices = response.context['devices']
        self.assertEqual(devices.count(), 2)
    
    def test_inventory_combined_filters(self):
        """Test combining type and status filters"""
        response = self.client.get(
            reverse('devices:inventory'),
            {'device_type': 'Router', 'status': 'Online'}
        )
        devices = response.context['devices']
        self.assertEqual(devices.count(), 1)
        self.assertEqual(devices.first().device_id, 'RTR-001')
    
    def test_inventory_no_results(self):
        """Test inventory with no matching devices"""
        response = self.client.get(reverse('devices:inventory'), {'device_type': 'Unknown'})
        devices = response.context['devices']
        self.assertEqual(devices.count(), 0)
    
    def test_inventory_empty_database(self):
        """Test inventory with no devices"""
        Device.objects.all().delete()
        response = self.client.get(reverse('devices:inventory'))
        devices = response.context['devices']
        self.assertEqual(devices.count(), 0)
    
    def test_inventory_filter_options_available(self):
        """Test that filter options are available in context"""
        response = self.client.get(reverse('devices:inventory'))
        self.assertIn('all_device_types', response.context)
        self.assertIn('all_statuses', response.context)
        self.assertIn('all_locations', response.context)


class SeedDataTest(TestCase):
    """Test seed_devices management command"""
    
    def test_seed_creates_15_devices(self):
        """Test seed command creates exactly 15 devices"""
        from django.core.management import call_command
        call_command('seed_devices')
        self.assertEqual(Device.objects.count(), 15)
    
    def test_seed_creates_5_routers(self):
        """Test seed command creates 5 routers"""
        from django.core.management import call_command
        call_command('seed_devices')
        routers = Device.objects.filter(device_type='Router').count()
        self.assertEqual(routers, 5)
    
    def test_seed_creates_5_switches(self):
        """Test seed command creates 5 switches"""
        from django.core.management import call_command
        call_command('seed_devices')
        switches = Device.objects.filter(device_type='Switch').count()
        self.assertEqual(switches, 5)
    
    def test_seed_creates_5_servers(self):
        """Test seed command creates 5 servers"""
        from django.core.management import call_command
        call_command('seed_devices')
        servers = Device.objects.filter(device_type='Server').count()
        self.assertEqual(servers, 5)
    
    def test_seed_creates_11_online(self):
        """Test seed command creates 11 online devices"""
        from django.core.management import call_command
        call_command('seed_devices')
        online = Device.objects.filter(status='Online').count()
        self.assertEqual(online, 11)
    
    def test_seed_creates_4_offline(self):
        """Test seed command creates 4 offline devices"""
        from django.core.management import call_command
        call_command('seed_devices')
        offline = Device.objects.filter(status='Offline').count()
        self.assertEqual(offline, 4)
    
    def test_seed_creates_5_locations(self):
        """Test seed command creates devices in 5 locations"""
        from django.core.management import call_command
        call_command('seed_devices')
        locations = Device.objects.values('location').distinct().count()
        self.assertEqual(locations, 5)
    
    def test_seed_idempotency(self):
        """Test seed command is idempotent (second run creates 0 devices)"""
        from django.core.management import call_command
        call_command('seed_devices')
        initial_count = Device.objects.count()
        
        call_command('seed_devices')
        final_count = Device.objects.count()
        
        self.assertEqual(initial_count, final_count)
        self.assertEqual(final_count, 15)
    
    def test_seed_preserves_existing_records(self):
        """Test seed command does not overwrite existing records"""
        from django.core.management import call_command
        
        # Create a custom device first
        custom_device = Device.objects.create(
            device_id='CUSTOM-001',
            device_name='Custom Device',
            device_type='Router',
            ip_address='10.0.0.1',
            status='Online',
            location='Custom Location'
        )
        
        custom_device_id = custom_device.id
        
        # Run seed command
        call_command('seed_devices')
        
        # Verify custom device still exists with same ID
        preserved_device = Device.objects.get(id=custom_device_id)
        self.assertEqual(preserved_device.device_id, 'CUSTOM-001')
        self.assertEqual(preserved_device.device_name, 'Custom Device')
        
        # Total should be 15 seed devices + 1 custom device
        self.assertEqual(Device.objects.count(), 16)
    
    def test_seed_location_distribution(self):
        """Test seed command distributes devices across 5 locations"""
        from django.core.management import call_command
        call_command('seed_devices')
        
        expected_locations = {'Chennai', 'Bengaluru', 'Hyderabad', 'Coimbatore', 'Mumbai'}
        actual_locations = set(
            Device.objects.values_list('location', flat=True).distinct()
        )
        self.assertEqual(actual_locations, expected_locations)


