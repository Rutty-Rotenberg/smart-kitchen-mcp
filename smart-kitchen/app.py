"""Smart Kitchen UI.  Run with:  streamlit run app.py
The UI calls the same services layer as the MCP server (it does not go through Claude).
Colors and fonts: .streamlit/config.toml (theme) and ui_components.py (stylesheet and HTML pieces)."""
from datetime import date

import streamlit as st

import seed_demo
import ui_components as ui
from config import EXPIRING_SOON_DAYS
from database.db import init_db
from integrations.recipe_api import RecipeAPIError
from services import (analysis_service, expiration_service, inventory_service, recipe_service,
                      shopping_service)

RTL = True  # set to False if the Hebrew layout looks odd on your screen
STATUS_FILTERS = {"הכל": None, "פג תוקף": "expired", "עומד לפוג": "expiring", "תקין": "ok", "ללא תאריך": "no_date"}

st.set_page_config(page_title="Smart Kitchen", page_icon="🍳", layout="wide")
init_db()
st.markdown(f"<style>{ui.STYLE}{ui.RTL_STYLE if RTL else ''}</style>", unsafe_allow_html=True)


def html(markup: str) -> None:
    st.markdown(markup, unsafe_allow_html=True)


def flash(message: str, kind: str = "success") -> None:
    """Remember a message across st.rerun() so the user sees what happened."""
    st.session_state["flash"] = (kind, message)


today = date.today()

# ---------------------------------------------------------------- sidebar
with st.sidebar:
    st.markdown("### 🍳 Smart Kitchen")
    if st.button("טען נתוני דמו", use_container_width=True):
        added = seed_demo.seed()
        flash(f"נוספו {len(added)} מוצרים" if added else "נתוני הדמו כבר קיימים", "info")
        st.rerun()
    with st.expander("איפוס נתוני דמו"):
        st.caption("מוחק את כל המלאי ורשימת הקניות וטוען נתונים עם תאריכי תפוגה עדכניים להיום. המתכונים נשמרים.")
        confirm = st.checkbox("אני מאשרת את האיפוס")
        if st.button("אפס") and confirm:
            added = seed_demo.reset()
            flash(f"המלאי אופס ונטענו {len(added)} מוצרים", "info")
            st.rerun()
    st.markdown("**מקרא**")
    html(" ".join(ui.badge(ui.STATUS_LABEL[s], ui.STATUS_KIND[s]) for s in ("ok", "expiring", "expired", "no_date")))
    st.caption("הממשק קורא ישירות לשכבת ה-services, אותה שכבה שהשרת של MCP משתמש בה.")

if "flash" in st.session_state:
    kind, message = st.session_state.pop("flash")
    getattr(st, kind)(message)

# ------------------------------------------------------------------- hero
html('<div class="sk-hero"><div class="sk-hero-title">🍳 Smart Kitchen</div>'
     '<div class="sk-hero-sub">המטבח החכם: יודע מה יש לך, מה עומד לפוג, ומה כדאי לבשל היום</div></div>')

summary = expiration_service.get_expiration_summary(EXPIRING_SOON_DAYS)
open_items = shopping_service.get_shopping_list()
html(ui.kpi_grid([
    ui.kpi_card("📦", summary["total_products"], "מוצרים במלאי", "brand"),
    ui.kpi_card("⏰", summary["expiring_soon_count"], f"עומדים לפוג ({EXPIRING_SOON_DAYS} ימים)", "amber"),
    ui.kpi_card("⚠️", summary["expired_count"], "פג תוקף", "red"),
    ui.kpi_card("🛒", len(open_items), "ברשימת הקניות", "green"),
]))

# the project's "heart": analyze_kitchen, shown as today's recommendation
analysis = analysis_service.analyze_kitchen(max_meals=1)
if analysis.get("suggested_meals"):
    best = analysis["suggested_meals"][0]
    html(ui.chef_card(best, [p["name"] for p in analysis["use_first"][:3]]))
    if best["missing"] and st.button("🛒 הוסף את מה שחסר לרשימת הקניות", type="primary", key="chef_add"):
        res = shopping_service.add_missing_from_recipe(best["recipe_id"])
        flash(f"נוספו לרשימה: {', '.join(res['added']) or 'כלום (הכל כבר ברשימה או במלאי)'}")
        st.rerun()

tab_inv, tab_exp, tab_rec, tab_shop = st.tabs(["📦 מלאי", "⏰ תפוגה", "🍽️ מתכונים", "🛒 קניות"])

# ------------------------------------------------------------------ inventory
with tab_inv:
    c1, c2 = st.columns([2, 3])
    query = c1.text_input("🔍 חיפוש לפי שם או קטגוריה (באנגלית)")
    chosen = c2.radio("סינון לפי סטטוס", list(STATUS_FILTERS), horizontal=True)
    products = inventory_service.search_product(query) if query else inventory_service.get_inventory()

    rows = []
    for p in products:
        days, status = expiration_service.product_status(p["expiration_date"], today)
        if STATUS_FILTERS[chosen] in (None, status):
            rows.append((p, days, status))
    if rows:
        st.caption(f"{len(rows)} מוצרים")
        html(ui.product_grid([ui.product_card(p, d, s) for p, d, s in rows]))
    else:
        st.info("אין מוצרים להצגה. אפשר להוסיף מוצר, או ללחוץ על 'טען נתוני דמו' בצד.")

    with st.expander("➕ הוספת מוצר"):
        with st.form("add_product_form", clear_on_submit=True):
            c1, c2, c3 = st.columns(3)
            name = c1.text_input("שם (באנגלית)")
            quantity = c2.number_input("כמות", min_value=0.0, value=1.0, step=1.0)
            unit = c3.text_input("יחידה", value="unit")
            c4, c5, c6 = st.columns(3)
            category = c4.text_input("קטגוריה")
            location = c5.selectbox("מיקום", ["fridge", "freezer", "pantry"])
            has_date = c6.checkbox("יש תאריך תפוגה", value=True)
            expiration = c6.date_input("תאריך תפוגה", value=today)
            if st.form_submit_button("הוסף", type="primary"):
                try:
                    inventory_service.add_product(
                        name, quantity, unit, category or None,
                        expiration.isoformat() if has_date else None, location)
                    flash(f"{name.strip().lower()} נוסף למלאי")
                    st.rerun()
                except ValueError as e:
                    st.error(str(e))

    with st.expander("✏️ עדכון / מחיקה"):
        if products:
            labels = {p["id"]: f'#{p["id"]}  {p["name"]}  ({p["quantity"]:g} {p["unit"]})' for p in products}
            pid = st.selectbox("בחרי מוצר", list(labels), format_func=labels.get)
            current = next(p for p in products if p["id"] == pid)
            c1, c2 = st.columns(2)
            new_qty = c1.number_input("כמות חדשה", min_value=0.0, value=float(current["quantity"]),
                                      step=1.0, key=f"qty_{pid}")
            new_exp = c2.text_input("תאריך תפוגה חדש (YYYY-MM-DD)",
                                    value=current["expiration_date"] or "", key=f"exp_{pid}")
            b1, b2 = st.columns(2)
            if b1.button("עדכן", key="update_btn", type="primary"):
                fields = {"quantity": new_qty}
                if new_exp.strip() and new_exp.strip() != (current["expiration_date"] or ""):
                    fields["expiration_date"] = new_exp.strip()
                try:
                    inventory_service.update_product(pid, **fields)
                    flash("המוצר עודכן")
                    st.rerun()
                except ValueError as e:
                    st.error(str(e))
            if b2.button("מחק", key="remove_btn"):
                inventory_service.remove_product(pid)
                flash("המוצר נמחק")
                st.rerun()

# ----------------------------------------------------------------- expiration
with tab_exp:
    days_ahead = st.slider("להתריע על מוצרים שיפוגו בתוך (ימים)", 1, 14, EXPIRING_SOON_DAYS)
    s = expiration_service.get_expiration_summary(days_ahead)
    html(ui.kpi_grid([
        ui.kpi_card("⚠️", s["expired_count"], "פג תוקף", "red"),
        ui.kpi_card("⏰", s["expiring_soon_count"], "עומד לפוג", "amber"),
        ui.kpi_card("✅", s["ok_count"], "תקינים", "green"),
        ui.kpi_card("📅", s["no_expiration_date_count"], "ללא תאריך", "brand"),
    ]))
    st.markdown("#### ציר התפוגה")
    timeline = []
    for p in inventory_service.get_inventory():
        days, status = expiration_service.product_status(p["expiration_date"], today, days_ahead)
        if days is not None:
            timeline.append((days, p, status))
    if timeline:
        html("".join(ui.timeline_row(p, d, st_) for d, p, st_ in sorted(timeline, key=lambda t: t[0])))
    else:
        st.info("אין מוצרים עם תאריך תפוגה.")
    st.caption("תאריך התפוגה משמש לתיעדוף ותזכורת בלבד, ואינו מבטיח שהמזון בטוח לצריכה.")

# -------------------------------------------------------------------- recipes
with tab_rec:
    total = recipe_service.count_recipes()
    c1, c2 = st.columns([1, 3])
    how_many = c1.number_input("כמה מתכונים לייבא", min_value=1, max_value=200, value=50)
    c2.markdown("<div style='height:1.9rem'></div>", unsafe_allow_html=True)
    if c2.button(f"⬇️ ייבא מתכונים מ-TheMealDB (כרגע שמורים {total})"):
        try:
            with st.spinner("מושך מתכונים..."):
                result = recipe_service.import_recipes(int(how_many))
            flash(f"נוספו {result['added']} מתכונים חדשים, סה\"כ {result['total_recipes']}")
            st.rerun()
        except RecipeAPIError as e:
            st.error(f"לא ניתן להתחבר ל-API: {e}")

    if total == 0:
        st.info("אין מתכונים שמורים. אפשר לייבא מתכונים בלחיצה על הכפתור.")
    else:
        limit = st.slider("כמה הצעות להציג", 3, 15, 5)
        suggestions = recipe_service.suggest_recipes(limit)
        if not suggestions:
            st.info("אף מתכון לא מתאים למלאי הנוכחי. כדאי להוסיף מוצרים (אפשר 'טען נתוני דמו').")
        for r in suggestions:
            details = recipe_service.get_recipe_details(r["recipe_id"])
            with st.container(border=True):
                html(ui.recipe_header(r["name"], details["category"], details["area"],
                                      r["match_percent"], r["expiring_used"]))
                html(ui.ingredient_chips(r["available"], r["missing"]))
                if r["missing"] and st.button("🛒 הוסף את החסר לרשימת הקניות", key=f"addmiss_{r['recipe_id']}"):
                    res = shopping_service.add_missing_from_recipe(r["recipe_id"])
                    flash(f"נוספו לרשימה: {', '.join(res['added']) or 'כלום'}")
                    st.rerun()
                with st.expander("מרכיבים והוראות הכנה"):
                    st.markdown("**מרכיבים:** " + ", ".join(
                        f'{i["ingredient_name"]} ({i["measure"]})' if i["measure"] else i["ingredient_name"]
                        for i in details["ingredients"]))
                    st.text(details["instructions"] or "")

# ------------------------------------------------------------------- shopping
with tab_shop:
    all_items = shopping_service.get_shopping_list(include_purchased=True)
    bought = sum(1 for i in all_items if i["is_purchased"])
    if all_items:
        pct = bought / len(all_items) * 100
        html(f"<div>🧺 קנית <b>{bought}</b> מתוך <b>{len(all_items)}</b> פריטים</div>"
             + ui.progress_bar(pct, "green"))

    with st.form("add_shopping_form", clear_on_submit=True):
        c1, c2 = st.columns([3, 1])
        item_name = c1.text_input("מוצר להוספה (באנגלית)")
        item_qty = c2.number_input("כמות", min_value=0.0, value=1.0, step=1.0)
        if st.form_submit_button("הוסף לרשימה", type="primary"):
            try:
                res = shopping_service.add_to_shopping_list(item_name, item_qty)
                if res["added"]:
                    flash(f'{res["name"]} נוסף לרשימה')
                else:
                    flash(f'{res["name"]} לא נוסף: {res["reason"]}', "warning")
                st.rerun()
            except ValueError as e:
                st.error(str(e))

    show_purchased = st.checkbox("הצג גם פריטים שנרכשו")
    items = shopping_service.get_shopping_list(include_purchased=show_purchased)
    if not items:
        st.info("הרשימה ריקה.")
    for item in items:
        c1, c2 = st.columns([5, 1])
        c1.markdown(ui.shopping_row(item, bool(item["is_purchased"])), unsafe_allow_html=True)
        if not item["is_purchased"] and c2.button("✓ נרכש", key=f'buy_{item["id"]}'):
            shopping_service.mark_as_purchased(item["id"])
            st.rerun()
