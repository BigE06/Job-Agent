from app.db import engine, Base
import app.models  # ensure Mission & MissionProposal are registered
Base.metadata.create_all(bind=engine)
print("Tables ensured.")
