from django.shortcuts import render
from django.db.models import Q, Count
from .models import Device


def dashboard(request):
    """Display network monitoring dashboard with device statistics"""
    devices = Device.objects.all()
    
    context = {
        'total_devices': devices.count(),
        'online_devices': devices.filter(status='Online').count(),
        'offline_devices': devices.filter(status='Offline').count(),
        'distinct_locations': devices.values('location').distinct().count(),
    }
    
    return render(request, 'dashboard.html', context)


def inventory(request):
    """Display device inventory with filtering and search"""
    devices = Device.objects.all()
    
    # Apply filters
    device_type = request.GET.get('device_type', '')
    status = request.GET.get('status', '')
    search_query = request.GET.get('search', '')
    
    if device_type:
        devices = devices.filter(device_type=device_type)
    
    if status:
        devices = devices.filter(status=status)
    
    if search_query:
        devices = devices.filter(
            Q(device_id__icontains=search_query) |
            Q(device_name__icontains=search_query) |
            Q(ip_address__icontains=search_query) |
            Q(location__icontains=search_query)
        )
    
    # Get unique values for filter dropdowns
    all_device_types = Device.objects.values_list('device_type', flat=True).distinct()
    all_statuses = Device.objects.values_list('status', flat=True).distinct()
    all_locations = Device.objects.values_list('location', flat=True).distinct()
    
    context = {
        'devices': devices,
        'device_type_filter': device_type,
        'status_filter': status,
        'search_query': search_query,
        'all_device_types': all_device_types,
        'all_statuses': all_statuses,
        'all_locations': all_locations,
    }
    
    return render(request, 'inventory.html', context)

