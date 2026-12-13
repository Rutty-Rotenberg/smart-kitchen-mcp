"""The UI's HTML pieces (no Streamlit needed): escaping, wording and color rules."""
import ui_components as ui


def product(**over):
    base = {"name": "eggs", "quantity": 10, "unit": "unit", "category": "dairy",
            "location": "fridge", "expiration_date": "2026-12-20"}
    return {**base, **over}


def test_dynamic_values_are_escaped():
    card = ui.product_card(product(name="<script>alert(1)</script>"), 5, "ok")
    assert "<script>" not in card.lower() and "&lt;script&gt;" in card.lower()
    assert "<img" not in ui.badge("<img src=x>", "red")
    assert "<b>" not in ui.shopping_row({"product_name": "<b>x</b>", "quantity": 1, "unit": "unit", "note": "<i>"})


def test_days_text():
    assert ui.days_text(None, "no_date") == "ללא תאריך"
    assert ui.days_text(-3, "expired") == "פג לפני 3 ימים"
    assert ui.days_text(-1, "expired") == "פג אתמול"
    assert ui.days_text(0, "expiring") == "פג היום"
    assert ui.days_text(1, "expiring") == "פג מחר"
    assert ui.days_text(9, "ok") == "עוד 9 ימים"


def test_status_decides_the_color():
    assert 'class="sk-card red"' in ui.product_card(product(), -2, "expired")
    assert 'class="sk-card amber"' in ui.product_card(product(), 2, "expiring")
    assert 'class="sk-card green"' in ui.product_card(product(), 20, "ok")
    assert 'class="sk-card gray"' in ui.product_card(product(expiration_date=None), None, "no_date")


def test_match_colors():
    assert [ui.match_kind(p) for p in (100, 70, 69.9, 40, 39.9, 0)] == ["green", "green", "amber", "amber", "red", "red"]


def test_timeline_bar_gets_longer_as_expiry_nears():
    def width(days, status):
        row = ui.timeline_row(product(), days, status)
        return int(row.split("width:")[1].split("%")[0])
    assert width(-1, "expired") == 100
    assert width(0, "expiring") > width(3, "expiring") > width(20, "ok") >= 6


def test_chef_card_and_chips():
    best = {"name": "Rappie Pie", "match_percent": 80.0, "available": ["Onion"], "missing": ["Chicken Stock"]}
    card = ui.chef_card(best, ["chicken breast"])
    assert "Rappie Pie" in card and "80% התאמה" in card and "chicken breast" in card
    assert "sk-chip have" in card and "sk-chip miss" in card and "Chicken Stock" in card


def test_shopping_row_marks_done_items():
    item = {"product_name": "Bread", "quantity": 1, "unit": "unit", "note": None}
    assert "sk-item done" in ui.shopping_row(item, True) and "sk-item done" not in ui.shopping_row(item, False)


def test_progress_bar_is_clamped():
    assert "width:100%" in ui.progress_bar(250) and "width:0%" in ui.progress_bar(-5)
