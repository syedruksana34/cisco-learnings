from django.db import models


class Device(models.Model):
    DEVICE_TYPE_CHOICES = [
        ('Router', 'Router'),
        ('Switch', 'Switch'),
        ('Server', 'Server'),
    ]
    
    STATUS_CHOICES = [
        ('Online', 'Online'),
        ('Offline', 'Offline'),
    ]
    
    device_id = models.CharField(max_length=20, unique=True)
    device_name = models.CharField(max_length=100)
    device_type = models.CharField(max_length=20, choices=DEVICE_TYPE_CHOICES)
    ip_address = models.GenericIPAddressField()
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='Online')
    location = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['device_id']
    
    def __str__(self):
        return f"{self.device_id} - {self.device_name} ({self.device_type})"

