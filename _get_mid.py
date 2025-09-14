from app.db import SessionLocal
from app.models import Mission
s = SessionLocal()
m = s.query(Mission).order_by(Mission.created_at.desc()).first()
print(m.id if m else "")
s.close()
