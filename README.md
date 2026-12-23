# Tasklane overdue worker

This command-only Django 5.2 service shares the Laravel MySQL 8 database. No web port, user API, migrations or second copy of tasks is needed. `overdue/models.py` declares an unmanaged model for four columns of `tasks`. All schema changes belong to Laravel.

## Setup

Run the Laravel migrations first. In an interactive MySQL administrator session set up a separate least-privilege account for the worker. For local MySQL 8.0.18+ use the following once. Save the generated password privately.

```sql
CREATE USER 'task_worker'@'127.0.0.1' IDENTIFIED BY RANDOM PASSWORD;
GRANT SELECT (id, status, due_date), UPDATE (status, updated_at)
ON tasklane.tasks TO 'task_worker'@'127.0.0.1';
```

From the repository on Windows, use Python 3.12 and PowerShell.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
notepad .env
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py test --settings=config.test_settings
.\.venv\Scripts\python.exe manage.py mark_overdue --dry-run
.\.venv\Scripts\python.exe -u manage.py mark_overdue --interval 60
```

On Linux run the following. For either platform use the same host, port and schema as Laravel. Keep DB_USERNAME=task_worker and supply its own DB_PASSWORD in .env or the service environment. For hosted MySQL provide a CA file through MYSQL_ATTR_SSL_CA and a hostname that matches the certificate. Copy the template only for a fresh install.

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
cp .env.example .env
# Edit .env with your local settings before continuing.
.venv/bin/python manage.py check
.venv/bin/python manage.py test --settings=config.test_settings
.venv/bin/python manage.py mark_overdue --dry-run
.venv/bin/python -u manage.py mark_overdue --interval 60
```

Tests create an in-memory SQLite table with a frozen clock, including all five statuses yesterday, today and tomorrow. They check the SQL query count, repeat runs, dry run and UTC boundary. The combined handoff also tests two simultaneous commands on real MySQL.

## Scheduling

`python manage.py mark_overdue` runs once. With `--interval 60` it executes immediately, closes the connection, waits 60 seconds and repeats. Stop a foreground process with Ctrl+C. Select **one** supervised schedule for deployment.

- On a host with a worker process, run the interval command with an absolute path to the virtual environment's Python, working directory set to this repository, restart on failure and on boot. See `deploy/tasklane-overdue.service.example` for a Linux systemd example. Provide the worker credentials privately.
- Or use an external scheduler every minute. For example, `* * * * * cd /srv/tasklane/django-overdue && /srv/tasklane/django-overdue/.venv/bin/python manage.py mark_overdue`. Use the one-shot command without --interval. On Windows Task Scheduler choose the venv python.exe, arguments `manage.py mark_overdue` and the repository as Start in. Repeat every minute indefinitely and retry failures.
- Collect the UTC timestamp and updated row count. Alert on nonzero exit, database errors or more than three minutes without successful runs. Test a restart and catch-up. Do not rely on visits to a website or a sleeping web service to trigger checks.

`overdue/service.py` issues a single conditional UPDATE for `due_date < today in UTC` and status TODO or IN_PROGRESS. It writes OVERDUE and updated_at. InnoDB rechecks the condition under the row lock. DONE, CLOSED, already overdue and due-today tasks remain unchanged. A repeat run updates zero unchanged rows. `--dry-run` only counts candidates. A real command affects every eligible task in the selected database. Never use a shared production database for tests.
