# User Manual — Super Admin

## User management
The **Users** page lists every account. From here you can:
- Filter by role.
- **Change a user's role** directly from the dropdown in the table.
- **Block/Unblock** an account — blocked users can't log in.
- Reset a user's password via the API (`POST /api/users/{id}/reset-password`).

## Departments & Branches
The **Departments & Branches** page lets you add or remove departments and
office branches, which then become available when raising tickets and
assigning staff.

## System Controls
- **Audit logs** — every admin action (user edits, blocks, role changes) is
  logged with who did it and when.
- **Database backup** — click **Create backup now** to run a real
  `pg_dump` snapshot of the database; download it from the backups list.
  Restore via `POST /api/admin/restore` with a `.sql` file if you ever need
  to roll back.

## Everything a Manager can do
As Super Admin you also see the full **Analytics** dashboard and can export
PDF/Excel reports, same as a Manager — plus you're the top of the
escalation chain, so critical unresolved SLA breaches ultimately land with
you if nobody below has acted.

## Security notes
- Change the default `JWT_SECRET_KEY` before any real deployment.
- Review the audit log periodically for unexpected role changes or blocks.
- Rate limiting is enabled on login/register/forgot-password to slow down
  brute-force attempts — check `slowapi` config in `app/api/auth.py` if you
  need to tune the limits for your traffic.
