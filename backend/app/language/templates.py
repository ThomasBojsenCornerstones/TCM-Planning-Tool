"""Rule sentences in plain Danish, generated from rule parameters. Never hand-written per rule.

`sentence(rule_type, params, settings)` returns what the rule card shows. Changing a parameter changes the
sentence; tests prove it for every rule type.
"""

from __future__ import annotations

import re
from typing import Any

DIMENSION_DA = {"height": "højde", "width": "bredde"}
DIMENSION_LABEL_DA = {"height": "Højde", "width": "Bredde"}

FIELD_DA = {
    "gtc": "teknologigruppe (GTC)",
    "family": "familie",
    "primary_sort_value": "første sorteringsværdi",
    "secondary_sort_value": "anden sorteringsværdi",
    "product_no": "varenummer",
    "item_group": "varegruppe",
    "height": "højde",
    "width": "bredde",
    "order_no": "ordrenummer",
    "ref_order_no": "referenceordre",
    "start_date": "startdato",
}
NUMERIC_FIELDS = {"primary_sort_value", "secondary_sort_value", "height", "width"}
DATE_FORMAT_DA = {"excel_date": "Excel-dato", "yyyymmdd": "ÅÅÅÅMMDD", "ddmmyy": "DDMMÅÅ"}
ORDINAL_DA = {1: "første", 2: "andet", 3: "tredje", 4: "fjerde"}
CHECK_DA = {
    "missing_gtc": "uden teknologigruppe (GTC)",
    "missing_rule": "hvis varegruppe ikke har en sorteringsregel",
    "missing_dimensions": "uden mål i varenavnet",
    "schedule_no_mismatch": "hvor kolonnerne med schedule-nummer ikke er ens",
}
EXAMPLE_ITEM_NAME = "EMNE 2144 x 580 x 16"


def join_da(items: list[str]) -> str:
    items = [i for i in items if i]
    if len(items) <= 1:
        return "".join(items)
    return ", ".join(items[:-1]) + " og " + items[-1]


def field_da(name: str) -> str:
    return FIELD_DA.get(name, name)


def direction_da(field: str, direction: str) -> str:
    if field in NUMERIC_FIELDS:
        return "største først" if direction == "desc" else "mindste først"
    return "A–Å" if direction == "asc" else "Å–A"


def _setting_value(settings: dict[str, Any] | None, key: str | None) -> Any:
    if not settings or not key:
        return None
    value = settings.get(key)
    return getattr(value, "value", value)


def _extract_example(params: dict) -> str | None:
    try:
        match = re.search(params["name_pattern"], EXAMPLE_ITEM_NAME)
        return match.group(params["group_index"]) if match else None
    except (re.error, IndexError, KeyError):
        return None


def sentence(rule_type: str, params: dict, settings: dict[str, Any] | None = None) -> str:
    p = params or {}
    if rule_type == "normalise":
        formats = join_da([DATE_FORMAT_DA.get(f, f) for f in p.get("accepted_date_formats", [])])
        statuses = _setting_value(settings, p.get("statuses_in_scope_setting"))
        scope = "Alle ordrer i eksporten" if statuses in (None, "all") else "Ordrer med de valgte statusser"
        return f"{scope} kommer med i planen. Startdatoer læses som {formats}."
    if rule_type == "inherit_from_reference":
        copied = join_da([field_da(f) for f in p.get("copy_fields", [])])
        return (
            f"En ordre med varegruppen {p.get('trigger_item_group')} følger ordren i feltet "
            f"{field_da(p.get('reference_field', ''))} og overtager dens {copied}."
        )
    if rule_type == "lookup_family":
        source = _setting_value(settings, p.get("family_source_setting"))
        if source == "m3_field_f3":
            return "Familien hentes fra feltet F 3 i M3."
        return "Varegruppen slås op i varegruppetabellen, og ordren får den familie, varegruppen kører sammen med."
    if rule_type == "extract_dimensions":
        dim = DIMENSION_LABEL_DA.get(p.get("dimension"), p.get("dimension"))
        ordinal = ORDINAL_DA.get(p.get("group_index"), f"nr. {p.get('group_index')}")
        example = _extract_example(p)
        tail = f" Eksempel: '{EXAMPLE_ITEM_NAME}' giver {example}." if example else ""
        return f"{dim} er det {ordinal} mål i varenavnet.{tail}"
    if rule_type == "primary_dimension":
        if p.get("behaviour_setting"):
            behaviour = _setting_value(settings, p.get("behaviour_setting"))
            if behaviour == "needs_decision":
                return "Ordrer, hvis varegruppe ikke har en sorteringsregel, lægges under Kræver beslutning."
            dim = DIMENSION_DA.get(p.get("legacy_default_dimension"), "")
            return (
                f"Ordrer, hvis varegruppe ikke har en sorteringsregel, sorteres efter {dim} "
                f"og markeres '{p.get('legacy_flag_text')}'."
            )
        return "For hver varegruppe står det i varegruppetabellen, om bredden eller højden gøres færdig først."
    if rule_type == "sequence":
        keys = p.get("keys") or []
        if not keys:
            return "Første sorteringsværdi er det mål, der gøres færdigt først. Anden sorteringsværdi er det andet mål."
        parts = [f"{field_da(k['field'])} ({direction_da(k['field'], k['direction'])})" for k in keys]
        text = "Ordrerne lægges i rækkefølge efter " + ", så ".join(parts) + "."
        breaks = p.get("block_break_fields") or []
        if breaks:
            text += f" En ny blok starter, når {join_da([field_da(f) for f in breaks])} skifter."
        return text[0].upper() + text[1:]
    if rule_type == "validate":
        checks = join_da([CHECK_DA.get(c, c) for c in p.get("checks", [])])
        return f"Før planen sendes, markeres ordrer {checks}."
    if rule_type == "manual":
        if p.get("reference_table") == "gtc_codes":
            return "Listen over teknologigrupper (GTC) og deres beskrivelser vedligeholdes i en tabel."
        if p.get("mode_setting"):
            mode = _setting_value(settings, p.get("mode_setting"))
            if mode == "pattern":
                return "Schedule-numre dannes automatisk som år + uge + løbenummer."
            return "Planlæggeren sætter startdato, starttid og schedule-nummer for hver blok."
        if p.get("mapping_file"):
            return "Planen sendes til M3 som en PMS170MI-uploadfil med de faste værdier fra fabrikkens opsætning."
        if p.get("work_centre"):
            return f"Schedule-numre på operationer i arbejdsstation {p['work_centre']} sættes manuelt."
        return "Udføres manuelt af planlæggeren."
    return "Reglen har ingen sætning endnu."
