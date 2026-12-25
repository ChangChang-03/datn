"""Required placement for newly registered student accounts."""
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.database import q_one



# learner_profiles.skipped previously used 0/1. Reserve -1 for an unfinished
# registration so older profiles, including profiles without a level, stay usable.
PENDING_PLACEMENT = -1
LEARNING_GOALS = ("foundation", "exam", "career")

def require_placement_for_new_student(db: Session, user_id: int) -> None:
    db.execute(text("INSERT INTO learner_profiles (user_id, skipped) VALUES (:id, :pending)"),
               {"id": user_id, "pending": PENDING_PLACEMENT})


def placement_pending(db: Session, user_id: int) -> bool:
    return bool(q_one(db, "SELECT 1 AS pending FROM learner_profiles WHERE user_id=:id AND skipped=:pending",
                      id=user_id, pending=PENDING_PLACEMENT))


