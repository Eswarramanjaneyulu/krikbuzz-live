
from datetime import datetime, timezone

from sqlalchemy import (
    String,
    Integer,
    Boolean,
    DateTime,
    ForeignKey,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base


def utcnow():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(
        String(255), unique=True, index=True
    )
    name: Mapped[str] = mapped_column(String(80))
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(20), default="fan")


class Match(Base):
    __tablename__ = "matches"

    id: Mapped[str] = mapped_column(
        String(40), primary_key=True
    )

    team1: Mapped[str] = mapped_column(
        String(80), default="India"
    )
    team2: Mapped[str] = mapped_column(
        String(80), default="Australia"
    )

    batting_first: Mapped[str] = mapped_column(
        String(80), default="team1"
    )

    match_format: Mapped[str] = mapped_column(
        String(10), default="T20"
    )
    status: Mapped[str] = mapped_column(
        String(20), default="LIVE"
    )
    current_innings: Mapped[int] = mapped_column(
        Integer, default=1
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow
    )


class Ball(Base):
    __tablename__ = "balls"

    __table_args__ = (
        UniqueConstraint(
            "match_id",
            "seq",
            name="uq_ball_match_seq",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    match_id: Mapped[str] = mapped_column(
        String(40), index=True, default="demo"
    )

    seq: Mapped[int] = mapped_column(Integer, index=True)
    innings: Mapped[int] = mapped_column(Integer, default=1)
    over: Mapped[int] = mapped_column(Integer)
    ball: Mapped[int] = mapped_column(Integer)

    batter: Mapped[str] = mapped_column(String(80))
    bowler: Mapped[str] = mapped_column(String(80))

    striker: Mapped[str] = mapped_column(
        String(80), default=""
    )
    non_striker: Mapped[str] = mapped_column(
        String(80), default=""
    )

    runs: Mapped[int] = mapped_column(Integer, default=0)
    total_runs: Mapped[int] = mapped_column(
        Integer, default=0
    )

    wicket: Mapped[bool] = mapped_column(
        Boolean, default=False
    )

    dismissed_batter: Mapped[str | None] = mapped_column(
        String(80), nullable=True
    )

    dismissal_kind: Mapped[str | None] = mapped_column(
        String(40), nullable=True
    )

    legal: Mapped[bool] = mapped_column(
        Boolean, default=True
    )

    commentary: Mapped[str] = mapped_column(
        Text, default=""
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow
    )


class Prediction(Base):
    __tablename__ = "predictions"

    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "match_id",
            "innings",
            "over",
            name="uq_prediction_user_over",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id")
    )

    match_id: Mapped[str] = mapped_column(
        String(40), default="demo"
    )

    innings: Mapped[int] = mapped_column(Integer)
    over: Mapped[int] = mapped_column(Integer)
    bucket: Mapped[str] = mapped_column(String(10))

    points: Mapped[int] = mapped_column(
        Integer, default=0
    )

    scored: Mapped[bool] = mapped_column(
        Boolean, default=False
    )


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id: Mapped[int] = mapped_column(primary_key=True)

    match_id: Mapped[str] = mapped_column(
        String(40), index=True, default="demo"
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id")
    )

    user_name: Mapped[str] = mapped_column(
        String(80)
    )

    text: Mapped[str] = mapped_column(Text)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow
    )
