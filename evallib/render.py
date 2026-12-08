"""The text of the guide, rendered from its data and nothing else (17.3). Sections 2, 4 to 9 are the spine's; section 3 is this
module's own, because a guide is read as tables (ID, what was planned, what success would look like, what was handed in) and
the words and rules are a legend printed once."""

from .spine import phasedoc

NOTHING = "nothing was handed in for this row"
NO_VALUE = "no value was recorded"


def _cell(value):
    return phasedoc._cell(value)


def _by_group(items):
    kids = {}
    for item in items:
        if item["kind"] in ("found", "before"):
            kids.setdefault(item.get("group"), []).append(item)
    return kids


def section3(items):
    if not items:
        return ["Nothing to score: there is no row."]
    out = []
    words = [i for i in items if i["kind"] == "word"]
    rules = [i for i in items if i["kind"] == "rule"]
    if words or rules:
        groups = ", ".join(dict.fromkeys([*(w["group"] for w in words), *(r["group"] for r in rules)]))
        out += [f"**How to score** ({groups}; printed once). `as worded`: as the row says, shown by evidence.", ""]
        out += phasedoc._table(["ID", "Meaning"], [[w["id"], f"{w['id'].split('-', 2)[2]}: {w['text']}"] for w in words]
                               + [[r["id"], r["text"]] for r in rules])
    kids = _by_group(items)
    heads = []
    for item in items:
        if item["kind"] in ("row", "measure-row", "objective") and item.get("group") not in heads:
            heads.append(item["group"])
    for head in heads:
        mine = [i for i in items if i["kind"] in ("row", "measure-row", "objective") and i.get("group") == head and i["state"] != "retired"]
        if not mine:
            continue
        out += ["", f"**{_cell(head)}**", ""]
        kind = mine[0]["kind"]
        usual = "as worded" if kind == "row" else None
        shows = kind != "row" or any(i.get("detail") != usual for i in mine)
        cols = {"row": ["ID", "What was planned", "What success would look like", "What was handed in"],
                "measure-row": ["ID", "Measure (target as worded)", "Target, in brief", "What was handed in"],
                "objective": ["ID", "Objective", "Scored by", "What was handed in"]}[kind]
        rows = []
        for item in mine:
            beside = sorted(kids.get(item["id"], []), key=lambda k: (k["kind"] != "found", k["id"]))
            beside = [f"{k['text']} ({k['id']})" for k in beside if k["state"] == "current"]
            if not beside:
                beside = [NO_VALUE if kind == "measure-row" else NOTHING if kind == "row" else ""]
            rows.append([item["id"], item["text"], *([item.get("detail", "")] if shows else []), "; ".join(beside)])
        if not shows:
            cols = [cols[0], cols[1], cols[3]]
        out += phasedoc._table(cols, rows)
    retired = [i["id"] for i in items if i["state"] == "retired"]
    if retired:
        out += ["", "Retired, kept for the record: " + "; ".join(f"{i['id']} ({i['text']})" for i in items if i["state"] == "retired") + "."]
    return out


def render_text(data):
    text = phasedoc.render_text(data)
    head, rest = text.split("## 3. What to do\n\n", 1)
    _, tail = rest.split("\n\n## 4. Assumptions\n", 1)
    return head + "## 3. What to do\n\n" + "\n".join(section3(data.get("items", []))) + "\n\n## 4. Assumptions\n" + tail


def render(data):
    from .spine.canon import canonical
    return render_text(data) + "```" + phasedoc.LABEL + "\n" + canonical(data).decode("utf-8") + "\n```\n"
