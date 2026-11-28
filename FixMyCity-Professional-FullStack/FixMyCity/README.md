# FixMyCity — Civic Operations Portal

A full-stack portfolio application by Sajith & Jihaa for reporting public infrastructure problems, coordinating repairs, and making progress visible to citizens. This edition replaces the original generic interface with a custom civic workspace and extends its SQLite data model and role-based workflows.

## Quick start (Windows)

1. Extract the ZIP and open the `FixMyCity` folder in VS Code.
2. Install Python 3.10 or newer if needed (Python 3.13 works). No pip packages, Node.js, XAMPP, API keys or internet access are required for core features.
3. Double-click `START_WINDOWS.bat`, or open a VS Code terminal and run `python app.py` (alternatively `py -3 app.py`).
4. Open **http://127.0.0.1:8002** in your browser. Keep the terminal open.
5. Stop the server using Ctrl+C. If the port is occupied, run `python app.py --port 8010` and open http://127.0.0.1:8010.

The SQLite database is created automatically under `data/app.db`. It persists across restarts. Use a fresh extracted folder to see the new demo accounts and six illustrative sample reports. The schema migration adds the new tables/priority column to old databases, but does not replace old users or seed data. Back up an existing database before moving it. To reset a demo, stop the server and delete the database and its `-wal`/`-shm` files (destructive).

## Demo accounts

All demo accounts use **FixMyCity123!**. One-click demo sign-in is available on the login screen.

| Name | Role | Email |
| --- | --- | --- |
| Sajith | Citizen | citizen@fixmycity.demo |
| Jihaa | Officer | officer@fixmycity.demo |
| Sajith Admin | Administrator | admin@fixmycity.demo |
| Jihaa Admin | Administrator | jihaa@fixmycity.demo |

Use separate browser profiles to demonstrate concurrent roles. Registration creates citizen accounts only. Demo credentials are not suitable for public deployment.

## Main features

- Citizen dashboard, issue explorer, own reports and followed cases.
- Search by title, description, city or unique case reference; filter by category, status and priority; sort by newest, priority or support count.
- Create reports with location, optional GPS coordinates, and validated JPEG/PNG evidence with preview. Open coordinates in OpenStreetMap.
- Support and follow cases, post comments, see the chronological progress history and receive persistent in-app notifications.
- Staff operations queue; review and resolve issues through validated state transitions. Staff cannot modify a case assigned to another staff member unless they are administrators.
- Administrator priority triage, assignment/reassignment, public bulletins, staff directory, comment removal and audit log.
- City insights with status, category and priority distributions, resolution percentage and CSV report export. Queue CSV export respects active filters.
- Original local SVG city illustration and six category illustrations; category art is not real photographic evidence. Citizen-uploaded photos are supported.
- Responsive sidebar navigation and mobile layouts; palette sampled from the supplied image: plum #774D78, lavender #AF8EB1, muted mint #B7D0CC and cream #F1E3C4, with deeper plum and off-white neutrals for contrast.

## Suggested portfolio demonstration

1. Sign in as Sajith, create a report, note its FMC reference, follow the case, support it and add a comment.
2. Sign out and sign in as Sajith Admin. Find the case in the operations queue, assign Jihaa and set high priority.
3. Sign in as Jihaa, open the assigned case and publish status updates (submitted → in review → in progress → resolved).
4. Return as Sajith. Inspect the case timeline and notifications. Open city insights and export the CSV.
5. Sign in as Jihaa Admin, publish a bulletin and review audit activity.

## Architecture

```text
HTML / CSS / JavaScript (public/)
        | JSON HTTP API, session cookie + CSRF header
Python HTTP server (app.py)
        | Role checks, workflow, notifications (domain.py)
SQLite (data/app.db)
```

- `public/images/`: original SVG illustrations, bundled locally.
- `app.py`: authentication, registration, PBKDF2 password hashes, session cookies, CSRF and origin validation, content security policy, HTTP API.
- `domain.py`: database schema, seed data, migration, issue handling, notifications and admin permissions.
- `tests/test_app.py`: HTTP integration tests with isolated temporary SQLite databases.
- `START_WINDOWS.bat`: Windows launcher; Dockerfile and CI workflow are included.

## Run checks

```powershell
python -m unittest discover -s tests -v
node --check public/app.js
node --check public/domain.js
```

Node is only needed for the optional JavaScript syntax checks. The Python integration tests exercise authentication, access control, CSRF, reporting, votes, comments, transitions, administrator triage, assignment, notification read state, moderation and bulletins.

## Docker (optional local use)

```sh
docker build -t fixmycity .
docker run --rm -p 127.0.0.1:8002:8000 -v fixmycity-data:/app/data fixmycity
```

## Scope and limitations

This is a functional local portfolio prototype, not a deployed municipal service. All sample incidents and locations are illustrative, not verified active incidents. Notifications are in-app and refresh on navigation/actions, not real-time push or email. OpenStreetMap links need internet; there is no embedded live map. The GPS feature depends on browser permission and device capabilities. Avoid identifiable people, private addresses and personal information when uploading images. It is not an emergency service.

Demo mode is enabled by default. `APP_DEMO=0` disables seeding on a new database; it does not remove existing demo accounts. Non-demo administrator provisioning requires a trusted operator. Public deployment would require a production server, HTTPS, secure cookies, rate limiting, moderation and privacy processes, stronger operational security, pagination/storage scaling, backups and municipal integration. Docker and CI are provided but not executed here. API integration and JavaScript syntax checks passed; browser navigation was blocked by the execution environment's browser policy, so visual rendering and device-specific behavior are not verified here.
