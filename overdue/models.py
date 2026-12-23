from django.db import models


class Task(models.Model):
    """Only the fields used by the worker. The full table belongs to Laravel."""

    id = models.BigAutoField(primary_key=True)
    due_date = models.DateField()
    status = models.CharField(max_length=16)
    updated_at = models.DateTimeField()

    class Meta:
        managed = False
        db_table = "tasks"
