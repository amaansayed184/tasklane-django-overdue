from datetime import timezone as tz

from django.utils import timezone

from .models import Task


def sweep(*, dry_run=False):
    now = timezone.now().astimezone(tz.utc)
    pending = Task.objects.filter(
        due_date__lt=now.date(), status__in=("TODO", "IN_PROGRESS")
    )
    if dry_run:
        return pending.count()
    # One conditional SQL UPDATE, no stale list of IDs and no read/write gap.
    return pending.update(status="OVERDUE", updated_at=now)
