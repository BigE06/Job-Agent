# Verify M2

## Observability
- Tail `logs/app.log` and confirm request IDs, timing, and HTMX fields:
  - `Get-Content .\logs\app.log -Tail 50 | Select-String "hx=1|trig=|target="`

## Admin UI
- Open `/missions/admin?token=devsecret`.
- Counts visible; change filters/sort and Apply → table updates.

## Jobs UX
- `/` shows job title + company + meta row (📅 posted, 📍 location, “View listing ↗”).

## Smoke
- `.\run.ps1 smoke` → health ok, job/app created, QA saved, mission proposed, admin rows ok.
