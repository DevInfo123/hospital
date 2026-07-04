# must-backend

Single monolithic backend for the MUST system, merging what used to be three
separate FastAPI microservices:

- **Identity/HR** (formerly `must-user-auth-service-backend` / muas) — users, roles, permissions, staff, LDAP sync, mail.
- **Hospital operations** (formerly `must-hospital-center-service-backend` / mhcs) — patients, visits, inventory, insurance, dispensing.
- **Workflow/audit** (formerly `must-audit-logs-service-backend` / macs) — chain-of-approval engine, audit log.

They now share one FastAPI process, one MySQL database, and one GraphQL
schema at `/graphql`. RabbitMQ is gone entirely — everything that used to be
a cross-service message (permission sync, `created_by` lookups, chain-of-approval
commits/validation, LDAP/dispensing/authority-cache updates) is now a plain
in-process async function call or direct method call.

## Status

Feature-complete port of all three services: ~85 GraphQL Query/Mutation
modules, ~81 database tables, the LDAP/mail/MinIO integrations, the
chain-of-approval workflow engine, and the CLI (backup, LDIF import).
Verified live against a real MySQL + Redis: server boots, all 81 tables
create, the startup permission bootstrap runs, and all three domains resolve
correctly through the shared auth layer.

## Local setup

```bash
cp .env.example .env   # fill in real secrets
docker compose up -d mysql redis
pip install -r requirements.txt
alembic revision --autogenerate -m "initial schema"   # first time only
alembic upgrade head
uvicorn main:app --reload
```

GraphiQL is available at `http://localhost:8000/gui` and the GraphQL endpoint
at `http://localhost:8000/graphql`, matching the original services'
conventions. REST endpoints (LDAP bulk sync, tribe/Excel import, user-roles
Redis refresh, inventory reports) are mounted at the paths they used before.

## CLI

```bash
python cli.py backup run-backup     # mysqldump -> gzip -> optional rsync to REMOTE_BACKUP_HOST
python cli.py ldap push-ldif <file> # bulk-import an LDIF file into the LDAP directory
```

## Notes on what changed vs. the original services

- **Database is MySQL, not Postgres.** The original services all used
  Postgres/asyncpg. Since Postgres allows a length-less `VARCHAR`
  (`Column(String, ...)`) and MySQL doesn't, rather than adding an explicit
  length to every one of the hundreds of columns written that way, there's a
  single global compile hook in `src/setup/database.py` that defaults
  unspecified `String` columns to `VARCHAR(255)` only when compiling DDL for
  MySQL.
- **Settings** (`src/setup/setting.py`) now use `pydantic.BaseSettings`
  instead of hand-rolled `os.environ.get(...)` — required env vars are
  validated at startup, `DEBUG_MODE` is a real bool (not the string
  `"True"`).
- **Database** (`src/setup/database.py` + `src/helpers/models.py`): every
  model across all three domains now shares one SQLAlchemy declarative base
  bound to one `metadata` object, so Alembic sees the whole schema at once.
- **RabbitMQ removed**: no `aio-pika`, no exchanges/queues, no correlation-id
  RPC dance. Every former queue is now a direct function call:
  - `permission-key` → `bootstrap_permissions()` at startup (`src/utils/service_permissions.py`)
  - `get-created-by-key` → `UserBase.get_users_by_ids(ids)`
  - `chain-of-approval-key` → `WorkflowBase.validate_chain_of_approval_request` / `commit_chain_of_approval`, wired directly into `ModuleBase.save_records`
  - `dispensing-key`, `ldap-routing-key`, `user-authorities-routing-key` → direct calls via `asyncio.create_task(...)` where the original fire-and-forget timing mattered
- **`strawberry-graphql` is pinned to a released version** (`0.320.1`), not
  the unreleased git commit the original services ran. Two real API changes
  had to be adapted for: `strawberry.union(name, types=(...))` became
  `Annotated[Union[...], strawberry.union(name)]`, and `GraphQLRouter`/`GraphQL`
  dropped their `debug`/`graphiql` bool params in favor of a single
  `graphql_ide: "graphiql" | None` param.
- **Backup schedule actually runs now**: the original cron job in all three
  services was fully commented out regardless of the `ALLOW_BACKUP` setting.
  It's now wired up (`src/schedules/__init__.py`) and respects that flag.
- A handful of real bugs surfaced and got fixed during the merge (frozen
  "current time" values computed once at import time, a global-mutable-state
  bug from mutating a shared input class, an unreachable permission check
  from a typo'd permission code, a missing SQLAlchemy relationship that would
  have crashed one mutation, `ModuleBase.is_exist` doing substring matching
  where every caller wanted exact matching). None of these change what the
  APIs are named or how they're called — just makes them behave the way the
  code already implied they should.

## Known follow-ups (not done in this pass)

- `python-ldap` needs OpenLDAP dev headers to build (`libldap2-dev`,
  `libsasl2-dev` — already in the Dockerfile); it can't be installed on a
  bare Windows dev machine without those, so it wasn't part of local
  verification here (everything else was — LDAP itself just wasn't reachable
  in the test environment, and fails gracefully when it isn't).
