import uuid
from django.db import models
from django.utils import timezone
from workflow_builder.models import Workflow


class ScCategory(models.Model):
    """Service Catalog Categories"""
    name = models.CharField(max_length=255)  # Changed to CharField for better performance
    description = models.TextField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)  # Added update tracking

    class Meta:
        db_table = "sc_category"
        verbose_name = "Service Category"
        verbose_name_plural = "Service Categories"
        ordering = ['-created_at']

    def __str__(self):
        return self.name


class ScCatalog(models.Model):
    """Service Catalog Items"""
    sc_category = models.ForeignKey(ScCategory, on_delete=models.SET_NULL, related_name='catalogs', null=True, blank=True)
    wf_id = models.ForeignKey(Workflow, on_delete=models.SET_NULL, related_name='catalogs', null=True, blank=True)
    name = models.CharField(max_length=255)  # Changed to CharField
    description = models.TextField(null=True, blank=True)  # Added description field
    form_json = models.JSONField(null=True, blank=True, help_text="JSON schema for request form")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)  # Added update tracking

    class Meta:
        db_table = "sc_catalog"
        verbose_name = "Catalog Item"
        verbose_name_plural = "Catalog Items"
        ordering = ['-created_at']
        # Add unique constraint for name within category
        unique_together = ['sc_category', 'name']

    def __str__(self):
        return f"{self.sc_category.name if self.sc_category else 'No Category'} - {self.name}"


class ScRequests(models.Model):
    """Service Catalog Requests"""
    
    # Explicitly define ID as UUID to match original migration
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('pending', 'Pending Approval'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]
    
    ASSIGNED_TYPE_CHOICES = [
        ('auto', 'Auto Assigned'),
        ('manual', 'Manual Assignment'),
        ('queue', 'Queue Based'),
    ]
    
    catalog = models.ForeignKey(ScCatalog, on_delete=models.SET_NULL, related_name='requests', null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft')
    assigned_type = models.CharField(max_length=20, choices=ASSIGNED_TYPE_CHOICES, null=True, blank=True)
    request_data = models.JSONField(null=True, blank=True, help_text="Form data submitted with request")
    notes = models.TextField(null=True, blank=True, help_text="Additional notes or comments")
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)  # Added update tracking
    completed_at = models.DateTimeField(null=True, blank=True)  # Track completion time
    
    class Meta:
        db_table = "sc_requests"
        verbose_name = "Service Request"
        verbose_name_plural = "Service Requests"
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status']),
            models.Index(fields=['created_at']),
            models.Index(fields=['catalog', 'status']),
        ]

    def __str__(self):
        return f"Request {self.id} - {self.catalog.name if self.catalog else 'No Catalog'} ({self.status})"
    
    def save(self, *args, **kwargs):
        # Auto-set completion time when status changes to completed
        if self.status == 'completed' and not self.completed_at:
            self.completed_at = timezone.now()
        super().save(*args, **kwargs)
