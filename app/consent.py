"""Agreeing to the privacy notice before anything is stored (ADR 0043)."""
from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from .models import Consent

VERSION = 1   # of web/privacy.html. Raise both when the notice changes in a way people must agree to: the apps ask again

FIRST = ("Read the privacy notice and agree to it before Klift stores anything. Klift asks when you open it. "
         "If your app doesn't ask, update it or open Klift in the browser.")


def agreed(db: Session, user_id: str) -> int | None:
    """The newest version the user agreed to. 0: an account from before the notice. None: a new account."""
    return db.scalar(select(func.max(Consent.version)).where(Consent.user_id == user_id))


def agree(db: Session, user_id: str) -> None:
    db.execute(insert(Consent).values(user_id=user_id, version=VERSION).on_conflict_do_nothing())
    db.commit()
