from django.db.models import Q
from django.shortcuts import render

from .models import Device


def dashboard(request):
	devices = Device.objects.all()
	context = {
		'total_devices': devices.count(),
		'online_count': devices.filter(status=Device.Status.ONLINE).count(),
		'offline_count': devices.filter(status=Device.Status.OFFLINE).count(),
		'location_count': devices.values('location').distinct().count(),
	}
	return render(request, 'devices/dashboard.html', context)


def device_list(request):
	devices = Device.objects.all()
	search = request.GET.get('search', '').strip()
	status = request.GET.get('status', '').strip()
	device_type = request.GET.get('device_type', '').strip()

	if search:
		devices = devices.filter(
			Q(device_name__icontains=search)
			| Q(device_id__icontains=search)
			| Q(ip_address__icontains=search)
			| Q(location__icontains=search)
		)
	if status in Device.Status.values:
		devices = devices.filter(status=status)
	if device_type in Device.DeviceType.values:
		devices = devices.filter(device_type=device_type)

	context = {
		'devices': devices,
		'search': search,
		'selected_status': status,
		'selected_type': device_type,
		'status_choices': Device.Status.choices,
		'type_choices': Device.DeviceType.choices,
		'result_count': devices.count(),
	}
	return render(request, 'devices/device_list.html', context)
