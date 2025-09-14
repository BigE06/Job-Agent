from app.db import SessionLocal
from app.models import Mission, MissionProposal
s = SessionLocal()
print("Missions:", s.query(Mission).count())
print("Proposals:", s.query(MissionProposal).count())
for p in s.query(MissionProposal).order_by(MissionProposal.created_at.desc()).limit(5):
    print(p.id[:8], p.mission_id[:8], p.proposed_rate_gbp, p.status)
s.close()
