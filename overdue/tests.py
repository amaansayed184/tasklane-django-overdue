from datetime import datetime, timedelta, timezone
from io import StringIO
from unittest.mock import patch

from django.core.management import call_command
from django.db import connection
from django.test import TransactionTestCase

from .models import Task
from .service import sweep


class DeadlineTests(TransactionTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        assert connection.vendor == "sqlite" and "memory" in str(connection.settings_dict["NAME"])
        with connection.schema_editor() as editor:
            editor.create_model(Task)

    @classmethod
    def tearDownClass(cls):
        with connection.schema_editor() as editor:
            editor.delete_model(Task)
        super().tearDownClass()

    def setUp(self):
        Task.objects.all().delete()

    def test_boundaries_and_idempotence(self):
        midnight = datetime(2026, 4, 10, tzinfo=timezone.utc)
        for days in [-1, 0, 1]:
            for status in ["TODO", "IN_PROGRESS", "DONE", "OVERDUE", "CLOSED"]:
                Task.objects.create(status=status, due_date=midnight.date() + timedelta(days=days),
                                    updated_at=midnight - timedelta(days=3))
        with patch("overdue.service.timezone.now", return_value=midnight):
            self.assertEqual(sweep(dry_run=True), 2)
            with self.assertNumQueries(1):
                self.assertEqual(sweep(), 2)
            self.assertEqual(sweep(), 0)
        self.assertEqual(Task.objects.filter(updated_at=midnight, status="OVERDUE").count(), 2)
        self.assertEqual(Task.objects.filter(status="DONE").count(), 3)
        self.assertEqual(Task.objects.filter(status="CLOSED").count(), 3)

    def test_dry_run_command(self):
        out = StringIO()
        call_command("mark_overdue", "--dry-run", stdout=out)
        self.assertIn("eligible=0", out.getvalue())
