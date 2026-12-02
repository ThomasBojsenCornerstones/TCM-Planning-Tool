"""Planning logic database.

Rules as data: rule instances, versions, settings and reference tables live here and are
loaded from `seed/`. Imports and plan runs are stored so every placement can be explained later.
All types are portable between SQLite and PostgreSQL.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Scope(Base):
    """global -> factory -> work centre / line."""

    __tablename__ = "scopes"

    id: Mapped[str] = mapped_column(String(120), primary_key=True)
    parent_id: Mapped[str | None] = mapped_column(ForeignKey("scopes.id"), nullable=True)
    kind: Mapped[str] = mapped_column(String(20))  # global | factory | work_centre
    name_da: Mapped[str] = mapped_column(String(200))
    config: Mapped[dict] = mapped_column(JSON, default=dict)  # m3 / import / export blocks
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    parent: Mapped[Scope | None] = relationship(remote_side=[id])


class Rule(Base):
    """A rule instance from the catalogue. Its behaviour comes from its type; its values from versions."""

    __tablename__ = "rules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    key: Mapped[str] = mapped_column(String(40), unique=True)
    type: Mapped[str] = mapped_column(String(40))
    step: Mapped[str] = mapped_column(String(20))
    title_da: Mapped[str] = mapped_column(String(200))
    description_en: Mapped[str] = mapped_column(Text, default="")
    scope_proposal: Mapped[str] = mapped_column(String(40), default="to_be_decided")
    source: Mapped[str] = mapped_column(Text, default="")

    versions: Mapped[list[RuleVersion]] = relationship(back_populates="rule", order_by="RuleVersion.version")
    assumptions: Mapped[list[RuleAssumption]] = relationship(back_populates="rule")


class RuleVersion(Base):
    """Parameters of a rule at one scope. Draft -> approved; approval records who and when."""

    __tablename__ = "rule_versions"
    __table_args__ = (UniqueConstraint("rule_id", "scope_id", "version"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    rule_id: Mapped[int] = mapped_column(ForeignKey("rules.id"))
    scope_id: Mapped[str] = mapped_column(ForeignKey("scopes.id"))
    version: Mapped[int] = mapped_column(Integer)
    params: Mapped[dict] = mapped_column(JSON, default=dict)
    status: Mapped[str] = mapped_column(String(20), default="draft")  # draft | approved | retired
    owner: Mapped[str | None] = mapped_column(String(120), nullable=True)
    change_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by: Mapped[str | None] = mapped_column(String(120), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    approved_by: Mapped[str | None] = mapped_column(String(120), nullable=True)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    rule: Mapped[Rule] = relationship(back_populates="versions")


class RuleAssumption(Base):
    __tablename__ = "rule_assumptions"
    __table_args__ = (UniqueConstraint("rule_id", "text"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    rule_id: Mapped[int] = mapped_column(ForeignKey("rules.id"))
    text: Mapped[str] = mapped_column(String(500))
    confirmed: Mapped[bool] = mapped_column(Boolean, default=False)
    confirmed_by: Mapped[str | None] = mapped_column(String(120), nullable=True)
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    rule: Mapped[Rule] = relationship(back_populates="assumptions")


class Setting(Base):
    __tablename__ = "settings"
    __table_args__ = (UniqueConstraint("key", "scope_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    key: Mapped[str] = mapped_column(String(80))
    scope_id: Mapped[str] = mapped_column(ForeignKey("scopes.id"))
    value: Mapped[object] = mapped_column(JSON)
    options: Mapped[list | None] = mapped_column(JSON, nullable=True)
    question_da: Mapped[str] = mapped_column(String(300), default="")
    options_da: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    extra: Mapped[dict] = mapped_column(JSON, default=dict)  # e.g. pattern for schedule numbers


class ItemGroup(Base):
    """Item-group table ('Højde eller Bredde først'): family and which dimension is finished first."""

    __tablename__ = "item_groups"
    __table_args__ = (UniqueConstraint("scope_id", "item_group"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    scope_id: Mapped[str] = mapped_column(ForeignKey("scopes.id"))
    item_group: Mapped[str] = mapped_column(String(40))
    family: Mapped[str] = mapped_column(String(40))
    finish_first: Mapped[str] = mapped_column(String(10))  # height | width
    business_name_da: Mapped[str | None] = mapped_column(String(200), nullable=True)
    source_text_width: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_text_height: Mapped[str | None] = mapped_column(Text, nullable=True)
    source: Mapped[str | None] = mapped_column(Text, nullable=True)


class GtcCode(Base):
    """Group technology classes (material / colour / carcass groups)."""

    __tablename__ = "gtc_codes"
    __table_args__ = (UniqueConstraint("scope_id", "gtc"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    scope_id: Mapped[str] = mapped_column(ForeignKey("scopes.id"))
    gtc: Mapped[str] = mapped_column(String(40))
    description: Mapped[str] = mapped_column(String(300), default="")
    field_c_unlabelled: Mapped[str | None] = mapped_column(String(40), nullable=True)


class ImportColumn(Base):
    """CMS100 export layout -> canonical order fields."""

    __tablename__ = "import_columns"
    __table_args__ = (UniqueConstraint("mapping", "column_index"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    mapping: Mapped[str] = mapped_column(String(80))
    column_index: Mapped[int] = mapped_column(Integer)
    column_letter: Mapped[str] = mapped_column(String(4))
    export_header: Mapped[str] = mapped_column(String(80))
    canonical_field: Mapped[str] = mapped_column(String(80))
    type: Mapped[str] = mapped_column(String(20))
    pad_to: Mapped[int | None] = mapped_column(Integer, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)


class ExportColumn(Base):
    """PMS170MI upload layout."""

    __tablename__ = "export_columns"
    __table_args__ = (UniqueConstraint("mapping", "position"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    mapping: Mapped[str] = mapped_column(String(80))
    position: Mapped[int] = mapped_column(Integer)
    column_letter: Mapped[str] = mapped_column(String(4))
    field: Mapped[str] = mapped_column(String(20))
    source: Mapped[str] = mapped_column(String(20))  # factory | factory_flag | order | plan | setting | empty
    value_or_rule: Mapped[str | None] = mapped_column(String(120), nullable=True)
    description: Mapped[str | None] = mapped_column(String(200), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)


class ImportBatch(Base):
    __tablename__ = "import_batches"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    scope_id: Mapped[str] = mapped_column(ForeignKey("scopes.id"))
    source: Mapped[str] = mapped_column(String(40))
    filename: Mapped[str | None] = mapped_column(String(300), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    report: Mapped[dict] = mapped_column(JSON, default=dict)
    orders: Mapped[list] = mapped_column(JSON, default=list)


class PlanRun(Base):
    __tablename__ = "plan_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    scope_id: Mapped[str] = mapped_column(ForeignKey("scopes.id"))
    import_batch_id: Mapped[int] = mapped_column(ForeignKey("import_batches.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    rule_versions: Mapped[dict] = mapped_column(JSON, default=dict)  # rule key -> version used
    settings: Mapped[dict] = mapped_column(JSON, default=dict)
    summary: Mapped[dict] = mapped_column(JSON, default=dict)
    items: Mapped[list] = mapped_column(JSON, default=list)  # planned orders with values and trace
    schedule: Mapped[dict] = mapped_column(JSON, default=dict)  # block id -> start date/time/schedule no
