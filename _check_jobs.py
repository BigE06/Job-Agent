from app.db import SessionLocal
from app.models import JobPost
s = SessionLocal()
rows = list(s.query(JobPost).order_by(JobPost.fetched_at.desc()).all())
print("JobPost count:", len(rows))
for j in rows[:10]:
    # Print: id, company, title, source
    print(j.id[:8], "|", (j.company or "-"), "|", (j.title or "-"), "|", getattr(j, "source", None))
s.close()
