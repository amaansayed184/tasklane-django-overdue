# Tasklane · Overdue worker

A scheduled Django command marks unfinished tasks overdue after their UTC due date. It reads the same MySQL table as the Laravel API, so an administrator can close expired work without a synchronization step.

**Python 3.12 · Django 5.2.20 · PyMySQL 1.2.4 · MySQL 8**

[Laravel API and schema](https://github.com/amaansayed184/tasklane-laravel-api) · [React workspace](https://github.com/amaansayed184/tasklane-react-frontend) · [Scheduling](#scheduling) · [Test results](#verification)

## How overdue handling works

```mermaid
flowchart LR
    A[TODO or IN_PROGRESS] -->|Assignee finishes on time| B[DONE]
    A -->|Django after UTC cutoff| C[OVERDUE]
    C -->|Admin through Laravel| D[CLOSED]
```

The [unmanaged model](overdue/models.py) maps only `id`, `due_date`, `status` and `updated_at`. Laravel owns the schema, authentication, project management and user-facing actions. React calls Laravel's [authenticated endpoints](https://github.com/amaansayed184/tasklane-laravel-api#json-contract). The worker runs as a management command with its own limited database account.

The [sweep](overdue/service.py) runs a single conditional update equivalent to the SQL below. The application supplies the UTC date and timestamp as parameters.

```sql
UPDATE tasks
SET status = 'OVERDUE', updated_at = ?
WHERE due_date < ? AND status IN ('TODO', 'IN_PROGRESS');
```

- A task is actionable throughout its due date. Laravel blocks late edits immediately, even between scheduled checks.
- InnoDB checks the update condition under the row lock. The command collects no stale list of IDs. Two concurrent runs can safely compete for the same rows.
- `DONE`, `CLOSED` and existing `OVERDUE` rows stay unchanged. Members cannot reopen or close overdue work. Only an admin may call `POST /api/tasks/{id}/close`.
- A missed interval is handled on the next successful cycle. A dry run counts candidates without writing.

## Setup

Follow the [Laravel setup](https://github.com/amaansayed184/tasklane-laravel-api#start-locally) first. Laravel runs `php artisan migrate --seed` for a local demo. Do not run Django migrations against this database. In an interactive MySQL administrator session set up a separate least-privilege account for the worker. For local MySQL 8.0.18+ use the following once. Save the generated password privately.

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

On Linux run the following. For either platform use the same host, port and schema as Laravel. Set `DB_HOST`, `DB_PORT` and `DB_DATABASE` in the local `.env` copied from [the template](.env.example). Keep `DB_USERNAME=task_worker` and supply its own `DB_PASSWORD` privately. For hosted MySQL provide a CA file through MYSQL_ATTR_SSL_CA and a hostname that matches the certificate. Copy the template only for a fresh install.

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

## Verification

The [tests](overdue/tests.py) run on private in-memory SQLite with a frozen clock. They cover the five statuses on yesterday, today and tomorrow, dry runs, the SQL query count and repeat execution. Always use `--settings=config.test_settings` for these unit tests.

| Local check | Observed result |
|---|---|
| `manage.py check` and unit suite | No system check issues, 2 tests passed |
| Two simultaneous commands on MySQL 8.0.46 | One changed 2 active rows. The other changed 0. A subsequent run changed 0 |
| Laravel readback | Both late open tasks became OVERDUE. Late DONE stayed DONE and a task due today stayed TODO |
| Repeating worker | A separate process observed the change through the API after 58.8 seconds in one 60-second interval test |
| Fresh database with limited permissions | Dry run counted 1, real run changed 1, repeated run changed 0 |

To repeat the [cross-service tests](https://github.com/amaansayed184/tasklane-laravel-api#integration-tests), use the parent directory layout in the API repository. Pause repeating workers for `checks/workflow.py` and start the interval worker for `checks/scheduled.py`. The fixture creates temporary projects. **Every real sweep checks all eligible rows**, so test only in a disposable database.

## Scheduling

`python manage.py mark_overdue` runs once. With `--interval 60` it executes immediately, closes the connection, waits 60 seconds and repeats. Stop a foreground process with Ctrl+C. Select **one** supervised schedule for deployment.

- On a host with a worker process, run the interval command with an absolute path to the virtual environment's Python, working directory set to this repository, restart on failure and on boot. See [the systemd template](deploy/tasklane-overdue.service.example) for a Linux systemd example. Provide the worker credentials privately.
- Or use an external scheduler every minute. For example, `* * * * * cd /srv/tasklane/django-overdue && /srv/tasklane/django-overdue/.venv/bin/python manage.py mark_overdue`. Use the one-shot command without --interval. On Windows Task Scheduler choose the venv python.exe, arguments `manage.py mark_overdue` and the repository as Start in. Repeat every minute indefinitely and retry failures.
- Collect the UTC timestamp and updated row count. Alert on nonzero exit, database errors or more than three minutes without successful runs. Test a restart and catch-up. Do not rely on visits to a website or a sleeping web service to trigger checks.

## Deployment status

The [live API](https://tasklane-malta.up.railway.app/api) and Django command share a Railway web container and a private MySQL service. The [GitHub Actions workflow](.github/workflows/deadlines.yml) schedules a run at 00:04 UTC each day with catch-up runs at 00:34 and 12:17 UTC. Due dates change at midnight UTC. Laravel blocks late edits even if GitHub delays a run.

GitHub stores only the scheduler token as `OVERDUE_TRIGGER_TOKEN`. An authenticated POST to the Laravel job route runs `python manage.py mark_overdue` inside Railway and returns the updated row count. No database credentials are sent to GitHub. There is no separate Django URL to open in the browser.

Use **Actions → Tasklane deadline check → Run workflow** to verify the deployed version. Two manual workflow runs on the hosted demo changed [two overdue rows](https://github.com/amaansayed184/tasklane-django-overdue/actions/runs/51553046968) and then [zero rows](https://github.com/amaansayed184/tasklane-django-overdue/actions/runs/51553604342). For redeployment follow the [Railway packaging instructions](https://github.com/amaansayed184/tasklane-laravel-api#redeploy-on-railway).
