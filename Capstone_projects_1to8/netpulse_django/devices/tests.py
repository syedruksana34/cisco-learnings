from django.contrib import admin
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse
from io import StringIO

from .admin import DeviceAdmin
from .models import Device


class DeviceModelTests(TestCase):
	def make_device(self, **overrides):
		values = {
			'device_id': 'RTR-801',
			'device_name': 'Core Router',
			'device_type': Device.DeviceType.ROUTER,
			'ip_address': '192.168.80.1',
			'location': 'Chennai',
		}
		values.update(overrides)
		return Device.objects.create(**values)

	def test_device_defaults_and_string_representation(self):
		device = self.make_device()

		self.assertEqual(device.status, Device.Status.ONLINE)
		self.assertEqual(str(device), 'RTR-801 - Core Router')
		self.assertIsNotNone(device.created_at)

	def test_device_id_is_unique(self):
		self.make_device()

		with self.assertRaises(IntegrityError):
			with transaction.atomic():
				self.make_device(device_name='Duplicate ID Router')


class DeviceAdminTests(TestCase):
	def test_device_is_registered_with_expected_admin_controls(self):
		self.assertIsInstance(admin.site._registry[Device], DeviceAdmin)
		self.assertEqual(
			DeviceAdmin.list_display,
			('device_id', 'device_name', 'device_type', 'ip_address', 'status', 'location'),
		)
		self.assertEqual(DeviceAdmin.search_fields, ('device_id', 'device_name', 'ip_address'))
		self.assertEqual(DeviceAdmin.list_filter, ('device_type', 'status'))
		self.assertEqual(DeviceAdmin.ordering, ('device_id',))


class DashboardViewTests(TestCase):
	def setUp(self):
		Device.objects.create(
			device_id='RTR-801',
			device_name='Core Router',
			device_type=Device.DeviceType.ROUTER,
			ip_address='192.168.80.1',
			status=Device.Status.ONLINE,
			location='Chennai',
		)
		Device.objects.create(
			device_id='SW-802',
			device_name='Branch Switch',
			device_type=Device.DeviceType.SWITCH,
			ip_address='10.80.0.2',
			status=Device.Status.OFFLINE,
			location='Bengaluru',
		)
		Device.objects.create(
			device_id='SRV-803',
			device_name='Database Server',
			device_type=Device.DeviceType.SERVER,
			ip_address='172.16.80.3',
			status=Device.Status.ONLINE,
			location='Chennai',
		)

	def test_dashboard_counts_total_status_and_distinct_locations(self):
		response = self.client.get(reverse('dashboard'))

		self.assertEqual(response.status_code, 200)
		self.assertEqual(response.context['total_devices'], 3)
		self.assertEqual(response.context['online_count'], 2)
		self.assertEqual(response.context['offline_count'], 1)
		self.assertEqual(response.context['location_count'], 2)
		self.assertContains(response, 'Add Device')
		self.assertContains(response, reverse('admin:devices_device_add'))

	def test_empty_dashboard_counts(self):
		Device.objects.all().delete()

		response = self.client.get(reverse('dashboard'))

		self.assertEqual(response.context['total_devices'], 0)
		self.assertEqual(response.context['online_count'], 0)
		self.assertEqual(response.context['offline_count'], 0)
		self.assertEqual(response.context['location_count'], 0)


class DeviceListViewTests(TestCase):
	def setUp(self):
		Device.objects.create(
			device_id='RTR-811',
			device_name='Chennai Core Router',
			device_type=Device.DeviceType.ROUTER,
			ip_address='192.168.81.1',
			status=Device.Status.ONLINE,
			location='Chennai',
		)
		Device.objects.create(
			device_id='RTR-812',
			device_name='Branch Router',
			device_type=Device.DeviceType.ROUTER,
			ip_address='192.168.81.2',
			status=Device.Status.OFFLINE,
			location='Bengaluru',
		)
		Device.objects.create(
			device_id='SW-813',
			device_name='Chennai Access Switch',
			device_type=Device.DeviceType.SWITCH,
			ip_address='10.81.0.3',
			status=Device.Status.OFFLINE,
			location='Chennai',
		)
		Device.objects.create(
			device_id='SRV-814',
			device_name='App Server',
			device_type=Device.DeviceType.SERVER,
			ip_address='172.16.81.4',
			status=Device.Status.ONLINE,
			location='Mumbai',
		)

	def test_inventory_lists_all_device_fields_and_add_link(self):
		response = self.client.get(reverse('device_list'))

		self.assertEqual(response.status_code, 200)
		self.assertEqual(response.context['result_count'], 4)
		self.assertContains(response, 'RTR-811')
		self.assertContains(response, 'Chennai Core Router')
		self.assertContains(response, '192.168.81.1')
		self.assertContains(response, 'Chennai')
		self.assertContains(response, reverse('admin:devices_device_add'))

	def test_search_matches_name_id_ip_or_location(self):
		queries = ('Chennai Core', 'RTR-811', '192.168.81.1', 'Chennai')
		for query in queries:
			with self.subTest(query=query):
				response = self.client.get(reverse('device_list'), {'search': query})
				self.assertEqual(response.status_code, 200)
				self.assertContains(response, 'RTR-811')

	def test_status_and_device_type_filters(self):
		offline = self.client.get(reverse('device_list'), {'status': Device.Status.OFFLINE})
		self.assertEqual(offline.context['result_count'], 2)
		self.assertContains(offline, 'RTR-812')
		self.assertContains(offline, 'SW-813')
		self.assertNotContains(offline, 'RTR-811')

		routers = self.client.get(reverse('device_list'), {'device_type': Device.DeviceType.ROUTER})
		self.assertEqual(routers.context['result_count'], 2)
		self.assertContains(routers, 'RTR-811')
		self.assertContains(routers, 'RTR-812')

	def test_combined_filters_and_empty_state(self):
		filtered = self.client.get(
			reverse('device_list'),
			{
				'search': 'Chennai',
				'status': Device.Status.OFFLINE,
				'device_type': Device.DeviceType.SWITCH,
			},
		)
		self.assertEqual(filtered.context['result_count'], 1)
		self.assertContains(filtered, 'SW-813')
		self.assertNotContains(filtered, 'RTR-812')

		empty = self.client.get(reverse('device_list'), {'search': 'NoSuchDevice'})
		self.assertEqual(empty.context['result_count'], 0)
		self.assertContains(empty, 'No matching devices')


class SeedDevicesCommandTests(TestCase):
	def test_seed_command_creates_expected_demo_inventory(self):
		output = StringIO()
		call_command('seed_devices', stdout=output)

		self.assertIn('Created 15; already existed 0; current total 15.', output.getvalue())
		self.assertEqual(Device.objects.count(), 15)
		self.assertEqual(Device.objects.filter(status=Device.Status.ONLINE).count(), 11)
		self.assertEqual(Device.objects.filter(status=Device.Status.OFFLINE).count(), 4)
		self.assertEqual(Device.objects.values('location').distinct().count(), 5)
		self.assertEqual(Device.objects.filter(device_type=Device.DeviceType.ROUTER).count(), 5)
		self.assertEqual(Device.objects.filter(device_type=Device.DeviceType.SWITCH).count(), 5)
		self.assertEqual(Device.objects.filter(device_type=Device.DeviceType.SERVER).count(), 5)

	def test_seed_command_is_idempotent_and_preserves_existing_device(self):
		existing = Device.objects.create(
			device_id='RTR-801',
			device_name='Learner Router',
			device_type=Device.DeviceType.ROUTER,
			ip_address='192.168.80.81',
			status=Device.Status.ONLINE,
			location='Learner Lab',
		)

		first_output = StringIO()
		call_command('seed_devices', stdout=first_output)
		self.assertIn('Created 14; already existed 1; current total 15.', first_output.getvalue())
		self.assertEqual(Device.objects.count(), 15)

		second_output = StringIO()
		call_command('seed_devices', stdout=second_output)
		self.assertIn('Created 0; already existed 15; current total 15.', second_output.getvalue())
		self.assertEqual(Device.objects.count(), 15)

		existing.refresh_from_db()
		self.assertEqual(existing.device_name, 'Learner Router')
		self.assertEqual(existing.ip_address, '192.168.80.81')

		self.assertEqual(Device.objects.filter(status=Device.Status.ONLINE).count(), 11)
		self.assertEqual(Device.objects.filter(status=Device.Status.OFFLINE).count(), 4)
		self.assertEqual(Device.objects.values('location').distinct().count(), 6)
