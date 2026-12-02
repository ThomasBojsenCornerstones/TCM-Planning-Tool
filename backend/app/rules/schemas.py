"""Parameter schema per rule type. Rule parameters are validated against these before they are stored."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

Dimension = Literal["height", "width"]
DateFormat = Literal["excel_date", "yyyymmdd", "ddmmyy"]


class _Params(BaseModel):
    model_config = ConfigDict(extra="forbid")


class NormaliseParams(_Params):
    accepted_date_formats: list[DateFormat] = Field(min_length=1)
    statuses_in_scope_setting: str


class InheritFromReferenceParams(_Params):
    trigger_item_group: str = Field(min_length=1)
    reference_field: str
    match_field: str
    copy_fields: list[str] = Field(min_length=1)


class LookupFamilyParams(_Params):
    reference_table: Literal["item_groups"]
    family_source_setting: str


class ExtractDimensionsParams(_Params):
    dimension: Dimension
    name_pattern: str
    group_index: int = Field(ge=1)
    decimal_separator: Literal[".", ","] = "."
    dimension_source_setting: str


class PrimaryDimensionParams(_Params):
    """Two forms: a lookup in the item-group table, or the behaviour for orders without a rule."""

    reference_table: Literal["item_groups"] | None = None
    field: str | None = None
    behaviour_setting: str | None = None
    legacy_default_dimension: Dimension | None = None
    legacy_flag_text: str | None = None

    @model_validator(mode="after")
    def _one_form(self) -> PrimaryDimensionParams:
        lookup = self.reference_table is not None and self.field is not None
        fallback = self.behaviour_setting is not None and self.legacy_default_dimension is not None
        if lookup == fallback:
            raise ValueError("primary_dimension needs either reference_table+field or behaviour_setting+default")
        return self

    @property
    def is_fallback(self) -> bool:
        return self.behaviour_setting is not None


SortField = Literal[
    "gtc",
    "family",
    "primary_sort_value",
    "secondary_sort_value",
    "product_no",
    "item_group",
    "height",
    "width",
    "order_no",
    "start_date",
]


class SortKey(_Params):
    field: SortField
    direction: Literal["asc", "desc"]


class SequenceParams(_Params):
    """Empty params: compute sort values. With keys: order the line."""

    keys: list[SortKey] | None = None
    legacy_excel_semantics: bool = True
    block_break_fields: list[SortField] = Field(default_factory=list)

    @property
    def is_ordering(self) -> bool:
        return bool(self.keys)


ValidateCheck = Literal["missing_gtc", "missing_rule", "missing_dimensions", "schedule_no_mismatch"]


class ValidateParams(_Params):
    checks: list[ValidateCheck] = Field(min_length=1)
    decision_checks: list[ValidateCheck] = Field(default_factory=list)


class ManualParams(BaseModel):
    """Manual steps describe planner work or adapter configuration; parameters are free-form."""

    model_config = ConfigDict(extra="allow")


PARAM_SCHEMAS: dict[str, type[BaseModel]] = {
    "normalise": NormaliseParams,
    "inherit_from_reference": InheritFromReferenceParams,
    "lookup_family": LookupFamilyParams,
    "extract_dimensions": ExtractDimensionsParams,
    "primary_dimension": PrimaryDimensionParams,
    "sequence": SequenceParams,
    "validate": ValidateParams,
    "manual": ManualParams,
}

RULE_TYPES = tuple(PARAM_SCHEMAS)


def validate_params(rule_type: str, params: dict) -> BaseModel:
    try:
        schema = PARAM_SCHEMAS[rule_type]
    except KeyError as exc:
        raise ValueError(f"Unknown rule type: {rule_type}") from exc
    return schema.model_validate(params or {})
