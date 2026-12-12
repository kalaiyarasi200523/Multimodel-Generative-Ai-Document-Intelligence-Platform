from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.db.session import Base, SessionLocal, engine
from app.models.models import User


def init_db() -> None:
    Base.metadata.create_all(bind=engine)
    db: Session = SessionLocal()
    try:
        demo_email = "analyst@docusphere.ai"
        existing = db.query(User).filter(User.email == demo_email).first()
        if not existing:
            demo_user = User(
                email=demo_email,
                full_name="Senior Document Analyst",
                organization="DocuSphere Enterprise",
                role="Lead AI Analyst",
                password_hash=hash_password("DocuSphere@2026"),
                is_active=True,
            )
            db.add(demo_user)
            db.commit()
    finally:
        db.close()
