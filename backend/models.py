from datetime import date

from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


db = SQLAlchemy(model_class=Base)


class Player(db.Model):
    __tablename__ = "player"

    player_id: Mapped[int] = mapped_column(primary_key=True)
    summoner_name: Mapped[str] = mapped_column(String(32))
    main_role: Mapped[str] = mapped_column(String(10))


class Champion(db.Model):
    __tablename__ = "champion"

    champion_id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(30))


class GameType(db.Model):
    __tablename__ = "game_type"

    game_type_id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(20))


class Match(db.Model):
    """The main table for requirement 1."""

    __tablename__ = "match"

    match_id: Mapped[int] = mapped_column(primary_key=True)
    match_date: Mapped[date]
    opponent_team: Mapped[str] = mapped_column(String(50))
    won: Mapped[bool]
    duration_minutes: Mapped[int]
    game_type_id: Mapped[int] = mapped_column(ForeignKey("game_type.game_type_id"))

    game_type: Mapped[GameType] = relationship()
    participants: Mapped[list["MatchParticipation"]] = relationship(
        back_populates="match",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="MatchParticipation.player_id",
    )


class MatchParticipation(db.Model):
    __tablename__ = "match_participation"

    match_id: Mapped[int] = mapped_column(
        ForeignKey("match.match_id", ondelete="CASCADE"), primary_key=True
    )
    player_id: Mapped[int] = mapped_column(ForeignKey("player.player_id"), primary_key=True)
    champion_id: Mapped[int] = mapped_column(ForeignKey("champion.champion_id"))
    kills: Mapped[int]
    deaths: Mapped[int]
    assists: Mapped[int]
    cs: Mapped[int]
    is_mvp: Mapped[bool] = mapped_column(default=False)

    match: Mapped[Match] = relationship(back_populates="participants")
    player: Mapped[Player] = relationship()
    champion: Mapped[Champion] = relationship()
