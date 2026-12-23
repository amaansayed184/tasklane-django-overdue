from time import sleep

from django.core.management.base import BaseCommand, CommandError
from django.db import connections
from django.utils.timezone import now

from overdue.service import sweep


class Command(BaseCommand):
    help = "Mark past-due active tasks OVERDUE in the shared MySQL database."

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true")
        parser.add_argument("--interval", type=int, help="Repeat every N seconds (minimum 10)")

    def handle(self, *args, **opts):
        interval = opts["interval"]
        if interval is not None and interval < 10:
            raise CommandError("Use an interval of at least 10 seconds.")
        while True:
            try:
                count = sweep(dry_run=opts["dry_run"])
                action = "eligible" if opts["dry_run"] else "updated"
                self.stdout.write(f"{now().isoformat()} {action}={count}")
                self.stdout.flush()
            finally:
                connections.close_all()
            if interval is None:
                return
            sleep(interval)
