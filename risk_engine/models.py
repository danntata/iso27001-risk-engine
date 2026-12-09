"""SQLAlchemy 2.0 ORM model for the risk register."""
from __future__ import annotations

from sqlalchemy import Boolean, Column, ForeignKey, Integer, String, Table, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from risk_engine.scoring import AppliedControl, RiskScore, score

ASSET_TYPES = ["Information", "Software", "Hardware", "Service", "People", "Physical"]
DEPARTMENTS = ["Finance", "HR", "IT Operations", "Engineering", "Customer Service", "Legal"]
CONTROL_STATUSES = ["Implemented", "Partially implemented", "Planned"]
TREATMENTS = ["Mitigate", "Accept", "Transfer", "Avoid"]


class Base(DeclarativeBase):
    """Declarative base."""


risk_controls = Table(
    "risk_controls",
    Base.metadata,
    Column("risk_id", ForeignKey("risks.id", ondelete="CASCADE"), primary_key=True),
    Column("control_id", ForeignKey("controls.id"), primary_key=True),
)


class Asset(Base):
    """An information asset in scope of the ISMS."""

    __tablename__ = "assets"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True)
    type: Mapped[str] = mapped_column(String(30))
    department: Mapped[str] = mapped_column(String(60))
    owner: Mapped[str] = mapped_column(String(80))
    criticality: Mapped[int] = mapped_column(Integer)  # 1-5
    description: Mapped[str] = mapped_column(Text, default="")

    vulnerabilities: Mapped[list[Vulnerability]] = relationship(
        back_populates="asset", cascade="all, delete-orphan"
    )
    risks: Mapped[list[Risk]] = relationship(back_populates="asset", cascade="all, delete-orphan")


class Threat(Base):
    """A threat source/event, categorised for control suggestion."""

    __tablename__ = "threats"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True)
    category: Mapped[str] = mapped_column(String(60))
    description: Mapped[str] = mapped_column(Text, default="")


class Vulnerability(Base):
    """A weakness of a specific asset that a threat could exploit."""

    __tablename__ = "vulnerabilities"
    id: Mapped[int] = mapped_column(primary_key=True)
    asset_id: Mapped[int] = mapped_column(ForeignKey("assets.id", ondelete="CASCADE"))
    description: Mapped[str] = mapped_column(Text)
    asset: Mapped[Asset] = relationship(back_populates="vulnerabilities")


class Control(Base):
    """An ISO 27001:2022 Annex A control and its status in this organisation."""

    __tablename__ = "controls"
    id: Mapped[str] = mapped_column(String(6), primary_key=True)  # e.g. "8.12"
    title: Mapped[str] = mapped_column(String(120))
    theme: Mapped[str] = mapped_column(String(20))
    effect: Mapped[str] = mapped_column(String(12))
    status: Mapped[str] = mapped_column(String(25), default="Planned")
    applicable: Mapped[bool] = mapped_column(Boolean, default=True)
    exclusion_justification: Mapped[str] = mapped_column(Text, default="")
    inclusion_reason: Mapped[str] = mapped_column(Text, default="")  # e.g. regulatory baseline

    risks: Mapped[list[Risk]] = relationship(secondary=risk_controls, back_populates="controls")


class Risk(Base):
    """A risk = asset x threat (x vulnerability), scored before and after controls."""

    __tablename__ = "risks"
    id: Mapped[int] = mapped_column(primary_key=True)
    asset_id: Mapped[int] = mapped_column(ForeignKey("assets.id", ondelete="CASCADE"))
    threat_id: Mapped[int] = mapped_column(ForeignKey("threats.id"))
    vulnerability_id: Mapped[int | None] = mapped_column(
        ForeignKey("vulnerabilities.id", ondelete="SET NULL"), nullable=True
    )
    likelihood: Mapped[int] = mapped_column(Integer)
    impact: Mapped[int] = mapped_column(Integer)
    owner: Mapped[str] = mapped_column(String(80))
    treatment: Mapped[str] = mapped_column(String(10), default="Mitigate")

    asset: Mapped[Asset] = relationship(back_populates="risks")
    threat: Mapped[Threat] = relationship()
    vulnerability: Mapped[Vulnerability | None] = relationship()
    controls: Mapped[list[Control]] = relationship(secondary=risk_controls, back_populates="risks")

    @property
    def ref(self) -> str:
        """Human-friendly reference, e.g. R-007."""
        return f"R-{self.id:03d}"

    @property
    def scoring(self) -> RiskScore:
        """Inherent/residual scores using only applicable controls."""
        applied = [AppliedControl(c.effect, c.status) for c in self.controls if c.applicable]
        return score(self.likelihood, self.impact, applied)
