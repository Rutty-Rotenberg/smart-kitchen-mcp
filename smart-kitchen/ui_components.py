"""Presentation helpers for the Streamlit UI: HTML snippets and the stylesheet.
Pure functions with no Streamlit import, so they can be tested. Every dynamic value is escaped."""
import html

PALETTE = {"brand": "#C8553D", "orange": "#E9842F", "green": "#4F8A5B", "amber": "#E0A030", "red": "#C0392B"}

STATUS_KIND = {"expired": "red", "expiring": "amber", "ok": "green", "no_date": "gray"}
STATUS_LABEL = {"expired": "פג תוקף", "expiring": "עומד לפוג", "ok": "תקין", "no_date": "ללא תאריך"}
CATEGORY_EMOJI = {"dairy": "🥛", "vegetable": "🥕", "fruit": "🍎", "meat": "🍗", "fish": "🐟", "baking": "🌾",
                  "grain": "🍚", "drinks": "🥤", "frozen": "🧊", "snack": "🍪"}
LOCATION_EMOJI = {"fridge": "🧊", "freezer": "❄️", "pantry": "🧺"}


def esc(value) -> str:
    return html.escape(str(value if value is not None else ""))


def days_text(days, status) -> str:
    if days is None:
        return "ללא תאריך"
    if days < -1:
        return f"פג לפני {-days} ימים"
    if days == -1:
        return "פג אתמול"
    if days == 0:
        return "פג היום"
    if days == 1:
        return "פג מחר"
    return f"עוד {days} ימים"


def badge(text, kind) -> str:
    return f'<span class="sk-badge {esc(kind)}">{esc(text)}</span>'


def chip(text, kind) -> str:
    return f'<span class="sk-chip {esc(kind)}">{esc(text)}</span>'


def match_kind(percent: float) -> str:
    return "green" if percent >= 70 else "amber" if percent >= 40 else "red"


def category_emoji(category) -> str:
    return CATEGORY_EMOJI.get((category or "").lower(), "🍽️")


def kpi_card(icon, value, label, kind="brand") -> str:
    return (f'<div class="sk-kpi {esc(kind)}"><div class="v">{esc(icon)} {esc(value)}</div>'
            f'<div class="l">{esc(label)}</div></div>')


def kpi_grid(cards: list[str]) -> str:
    return '<div class="sk-kpis">' + "".join(cards) + "</div>"


def product_card(p: dict, days, status) -> str:
    kind = STATUS_KIND[status]
    where = f'{LOCATION_EMOJI.get(p["location"], "")} {p["location"]}'
    category = f' · {p["category"]}' if p.get("category") else ""
    date_part = f'<span class="d">{esc(p["expiration_date"])}</span>' if p.get("expiration_date") else ""
    qty = f"{p['quantity']:g}"
    name = str(p["name"]).title()
    return (f'<div class="sk-card {kind}">'
            f'<div class="t">{category_emoji(p.get("category"))} {esc(name)}</div>'
            f'<div class="m">{esc(qty)} {esc(p["unit"])} · {esc(where)}{esc(category)}</div>'
            f'<div>{badge(days_text(days, status), kind)} {date_part}</div></div>')


def product_grid(cards: list[str]) -> str:
    return '<div class="sk-grid">' + "".join(cards) + "</div>"


def timeline_row(p: dict, days, status, window: int = 7) -> str:
    kind = STATUS_KIND[status]
    width = 100 if days < 0 else max(6, min(100, round((window - days) / window * 100)))
    qty = f"{p['quantity']:g}"
    name = str(p["name"]).title()
    return (f'<div class="sk-row"><div class="n">{category_emoji(p.get("category"))} '
            f'{esc(name)}<span class="q"> · {esc(qty)} {esc(p["unit"])}</span></div>'
            f'<div class="sk-bar"><div class="sk-bar-fill {kind}" style="width:{width}%"></div></div>'
            f'<div>{badge(days_text(days, status), kind)}</div></div>')


def recipe_header(name, category, area, match: float, expiring_used: list) -> str:
    kind = match_kind(match)
    tags = " · ".join(esc(t) for t in (category, area) if t)
    flame = badge("⏰ מנצל מוצר שעומד לפוג", "amber") if expiring_used else ""
    return (f'<div class="sk-rhead"><span class="sk-rname">🍽️ {esc(name)}</span> '
            f'{badge(f"{match:g}% התאמה", kind)} {flame}</div>'
            f'<div class="sk-tags">{tags}</div>'
            f'<div class="sk-bar"><div class="sk-bar-fill {kind}" style="width:{max(0, min(100, match))}%"></div></div>')


def ingredient_chips(available: list, missing: list) -> str:
    have = "".join(chip(f"✓ {a}", "have") for a in available)
    miss = "".join(chip(f"✗ {m}", "miss") for m in missing)
    return f'<div class="sk-chips">{have}{miss}</div>'


def chef_card(best: dict, use_first: list[str]) -> str:
    percent = best["match_percent"]
    kind = match_kind(percent)
    joined = ", ".join(use_first)
    first = f'<div class="sk-chef-line">🔥 כדאי לנצל קודם: <b><bdi>{esc(joined)}</bdi></b></div>' if use_first else ""
    return (f'<div class="sk-chef"><div class="sk-chef-title">👨‍🍳 המלצת השף להיום</div>'
            f'<div class="sk-rhead"><span class="sk-rname">{esc(best["name"])}</span> '
            f'{badge(f"{percent:g}% התאמה", kind)}</div>{first}'
            f'{ingredient_chips(best["available"], best["missing"])}</div>')


def shopping_row(item: dict, done: bool = False) -> str:
    qty = f"{item['quantity']:g}"
    note = f'<span class="q"> · {esc(item["note"])}</span>' if item.get("note") else ""
    text = f'{esc(item["product_name"])} <span class="q">({esc(qty)} {esc(item["unit"])})</span>{note}'
    css = "sk-item done" if done else "sk-item"
    icon = "✅" if done else "🛒"
    return f'<div class="{css}">{icon} {text}</div>'


def progress_bar(percent: float, kind="green") -> str:
    return f'<div class="sk-bar big"><div class="sk-bar-fill {esc(kind)}" style="width:{max(0, min(100, percent))}%"></div></div>'


STYLE = """
@import url('https://fonts.googleapis.com/css2?family=Heebo:wght@400;600;800&display=swap');
html, body, .stApp, [data-testid="stSidebar"], button, input, textarea { font-family: 'Heebo','Segoe UI',Arial,sans-serif; }
.block-container { padding-top: 1.6rem; max-width: 1180px; }
[data-testid="stSidebar"] { background: #E9EEF3; }
.stTabs [data-baseweb="tab-list"] { gap: 6px; }
.stTabs [data-baseweb="tab"] { font-size: 1.05rem; font-weight: 600; padding: 10px 20px; border-radius: 12px 12px 0 0; }
.stButton > button, .stFormSubmitButton > button { border-radius: 12px; font-weight: 600; padding: .45rem 1.1rem; }
[data-testid="stVerticalBlockBorderWrapper"] { border-radius: 18px; background: #fff; }

.sk-hero { background: linear-gradient(135deg, #C8553D 0%, #E9842F 100%); color: #fff; border-radius: 24px;
  padding: 28px 32px; margin-bottom: 18px; box-shadow: 0 10px 28px rgba(200,85,61,.28); }
.sk-hero-title { font-size: 2.2rem; font-weight: 800; letter-spacing: .3px; }
.sk-hero-sub { opacity: .93; font-size: 1.08rem; margin-top: 4px; }

.sk-kpis { display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 14px; margin-bottom: 18px; }
.sk-kpi { background: #fff; border-radius: 18px; padding: 16px 18px; box-shadow: 0 2px 10px rgba(31,41,51,.08); border-top: 5px solid #ccc; }
.sk-kpi .v { font-size: 1.9rem; font-weight: 800; line-height: 1.15; }
.sk-kpi .l { color: #667085; font-size: .92rem; margin-top: 2px; }
.sk-kpi.brand { border-top-color: #C8553D; } .sk-kpi.green { border-top-color: #4F8A5B; }
.sk-kpi.amber { border-top-color: #E0A030; } .sk-kpi.red { border-top-color: #C0392B; }

.sk-chef { background: #fff; border: 2px solid #E9842F; border-radius: 22px; padding: 18px 24px; margin-bottom: 12px;
  box-shadow: 0 6px 18px rgba(233,132,47,.18); }
.sk-chef-title { font-weight: 800; color: #C8553D; margin-bottom: 4px; }
.sk-chef-line { margin: 6px 0; color: #3E4C59; }

.sk-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(230px, 1fr)); gap: 14px; margin: 10px 0 20px; }
.sk-card { background: #fff; border-radius: 16px; padding: 14px 16px; box-shadow: 0 2px 10px rgba(31,41,51,.08);
  border-inline-start: 6px solid #9AA5B1; transition: transform .15s ease, box-shadow .15s ease; }
.sk-card:hover { transform: translateY(-3px); box-shadow: 0 10px 22px rgba(31,41,51,.15); }
.sk-card.green { border-inline-start-color: #4F8A5B; } .sk-card.amber { border-inline-start-color: #E0A030; }
.sk-card.red { border-inline-start-color: #C0392B; }
.sk-card .t { font-weight: 700; font-size: 1.12rem; }
.sk-card .m { color: #667085; font-size: .9rem; margin: 4px 0 9px; }
.sk-card .d { color: #667085; font-size: .82rem; }

.sk-badge { display: inline-block; padding: 2px 11px; border-radius: 999px; font-size: .8rem; font-weight: 600; }
.sk-badge.green { background: #E3F1E6; color: #2F6B3C; } .sk-badge.amber { background: #FDF0D5; color: #8A5A00; }
.sk-badge.red { background: #F9DEDA; color: #9A2B1C; } .sk-badge.gray { background: #E6EBF0; color: #52606D; }

.sk-bar { height: 10px; background: #E3E9EF; border-radius: 999px; overflow: hidden; }
.sk-bar.big { height: 14px; margin: 6px 0 4px; }
.sk-bar-fill { height: 100%; border-radius: 999px; transition: width .4s ease; }
.sk-bar-fill.green { background: #4F8A5B; } .sk-bar-fill.amber { background: #E0A030; }
.sk-bar-fill.red { background: #C0392B; } .sk-bar-fill.gray { background: #9AA5B1; }

.sk-row { display: grid; grid-template-columns: minmax(140px, 1.2fr) 2fr auto; align-items: center; gap: 16px; background: #fff;
  border-radius: 14px; padding: 10px 16px; margin-bottom: 8px; box-shadow: 0 1px 6px rgba(31,41,51,.07); }
.sk-row .n { font-weight: 600; } .q { color: #667085; font-weight: 400; font-size: .88rem; }

.sk-rhead { display: flex; flex-wrap: wrap; align-items: center; gap: 10px; margin-bottom: 4px; }
.sk-rname { font-weight: 800; font-size: 1.2rem; } .sk-tags { color: #667085; font-size: .86rem; margin-bottom: 8px; }
.sk-chips { margin: 10px 0 2px; }
.sk-chip { display: inline-block; margin: 3px 4px 3px 0; padding: 3px 12px; border-radius: 999px; font-size: .86rem; }
.sk-chip.have { background: #E3F1E6; color: #2F6B3C; } .sk-chip.miss { background: #fff; border: 1px dashed #C0392B; color: #9A2B1C; }

.sk-item { background: #fff; border-radius: 14px; padding: 12px 16px; margin: 4px 0; box-shadow: 0 1px 6px rgba(31,41,51,.07); font-weight: 600; }
.sk-item.done { opacity: .55; text-decoration: line-through; }
"""

RTL_STYLE = """
.stApp, [data-testid="stSidebar"] { direction: rtl; }
[data-testid="stDataFrame"], .sk-card .t { direction: ltr; text-align: right; }
"""
