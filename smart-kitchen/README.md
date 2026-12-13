# Smart Kitchen – המטבח החכם

שרת **MCP** שמאפשר ל-Claude לנהל מטבח ביתי בשיחה טבעית: מלאי, תפוגה, מתכונים ורשימת קניות.
אפשר גם להשתמש בו דרך ממשק גרפי (Streamlit) שקורא לאותה לוגיקה, בלי Claude.

**טכנולוגיות:** Python · MCP (FastMCP, stdio) · Pydantic · SQLite · TheMealDB API · Streamlit · pytest

## מה המערכת עושה

| מודול | מה אפשר לעשות |
|---|---|
| מלאי | להוסיף, לעדכן, למחוק ולחפש מוצרים. אותו מוצר יכול להופיע כמה פעמים (אצוות עם תאריכי תפוגה שונים) |
| תפוגה | לזהות מוצרים שפג תוקפם, מוצרים שעומדים לפוג (ברירת מחדל: 3 ימים), וסיכום מצב |
| מתכונים | ייבוא מתכונים אמיתיים מ-TheMealDB, התאמה למלאי באחוזים, זיהוי מרכיבים חסרים, עדיפות למתכונים שמנצלים מוצרים לפני שיפוגו |
| רשימת קניות | הוספה ידנית או מתכון (רק מה שחסר), מניעת כפילויות, סימון "נרכש" |
| עוזר חכם | `analyze_kitchen`: ניתוח אחד שמחבר הכל: מה לנצל קודם, מה פג, מה להכין, מה לקנות |

## ארכיטקטורה

```
Claude  ──MCP──▶  server.py ──▶ tools/      (שכבה דקה: שם, תיאור, פרמטרים)
                                  │
Streamlit (app.py) ─────────────▶ services/   (הלוגיקה העסקית – כל ההחלטות כאן)
                                  │
                       database/ (SQLite)   integrations/ (TheMealDB)
```

- **Claude לא ניגש למסד הנתונים ישירות.** כל פעולה עוברת דרך כלי MCP ← service ← מסד.
- שכבת ה-`services` לא יודעת כלום על MCP, ולכן אותה לוגיקה משרתת גם את Claude וגם את הממשק, וקל לבדוק אותה.

```
smart-kitchen/
├── server.py                 נקודת הכניסה של שרת ה-MCP
├── app.py                    ממשק Streamlit (עיצוב: ui_components.py ו-.streamlit/config.toml)
├── ui_components.py          רכיבי HTML וסגנון לממשק (נבדקים ב-tests)
├── config.py                 הגדרות (ימי התראה, משקלי דירוג, מוצרי בסיס)
├── seed_demo.py              ממלא מלאי לדוגמה
├── tools/                    כלי MCP (+ Resources ו-Prompts ב-assistant_tools.py), common.py = מעטפת התשובה והשגיאות
├── models/                   מודלים של Pydantic לבדיקת קלט של כל כלי
├── services/                 inventory, expiration, recipe, shopping, analysis
├── database/                 schema.sql, db.py
├── integrations/recipe_api.py  לקוח TheMealDB
├── claude_desktop_config.example.json   קטע config להעתקה
└── tests/                    62 פונקציות בדיקה
```

## הכלים (19) + Resources + Prompts

- **מלאי:** `add_product`, `get_inventory`, `update_product`, `remove_product`, `search_product`
- **תפוגה:** `get_expiring_products`, `get_expired_products`, `get_expiration_summary`
- **מתכונים:** `import_recipes_from_api`, `search_recipes_online`, `suggest_recipes`, `get_recipe_details`, `find_missing_ingredients`
- **קניות:** `create_shopping_list`, `add_to_shopping_list`, `add_missing_to_shopping_list`, `get_shopping_list`, `mark_as_purchased`
- **עוזר:** `analyze_kitchen`
- **Resources:** `kitchen://inventory`, `kitchen://shopping-list`
- **Prompts:** `analyze_my_kitchen`, `plan_dinner`

## האלגוריתם החכם

1. **דחיפות מוצר:** מוצר שעומד לפוג בתוך 7 ימים מקבל ציון 0–100 (קרוב יותר = גבוה יותר). כמות גדולה במיוחד (לפחות פי 2 מהחציון של מוצרים באותה יחידה) מוסיפה 20.
2. **התאמת מתכון:** `אחוז התאמה = מרכיבים זמינים ÷ מרכיבים סה"כ × 100`. מלח, פלפל ומים לא נספרים. מוצר שפג תוקפו לא נחשב זמין.
3. **דירוג:** `ציון = אחוז התאמה + 0.25 × סכום הדחיפות של המוצרים שהמתכון מנצל`.
   כך מתכון שמשתמש בעוף שפג מחרתיים מנצח מתכון שמשתמש בביצים שיפוגו בעוד שלושה שבועות.
4. **נירמול שמות:** `Tomatoes`, `tomato ` ו-`Tomato` נחשבים אותו מוצר.

כל המספרים (7 ימים, 20, 0.25 ועוד) נמצאים ב-`config.py` וקל לשנות אותם.

## התקנה והרצה

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

**בדיקות:** `pytest`

**נתוני דוגמה:** `python seed_demo.py`  (לאיפוס המלאי ורשימת הקניות ולנתונים עם תאריכים עדכניים להיום: `python seed_demo.py --reset`; המתכונים נשמרים)

**ממשק גרפי:** `streamlit run app.py`

**חיבור ל-Claude Desktop:** Settings ← Developer ← Edit Config (הקובץ ב-Windows: `%APPDATA%\Claude\claude_desktop_config.json`), ולהוסיף:
```json
{
  "mcpServers": {
    "smart-kitchen": {
      "command": "C:/path/to/smart-kitchen/.venv/Scripts/python.exe",
      "args": ["C:/path/to/smart-kitchen/server.py"]
    }
  }
}
```
ואז Exit מלא של Claude Desktop ופתיחה מחדש. בשיחה: "ייבא מתכונים מה-API", ואחר כך "השתמש ב-analyze_kitchen".

**בדיקה בלי מודל (MCP Inspector):** `npx @modelcontextprotocol/inspector python server.py`, ואז Connect ← Tools ← List Tools.

**לוגים:** `%APPDATA%\Claude\logs\mcp-server-smart-kitchen.log`. שם מופיעה כל שגיאה בעליית השרת.

## עמידה בדרישות המשימה

| דרישה | איפה זה במערכת |
|---|---|
| שרת FastMCP שרץ ב-stdio | `server.py`: `FastMCP("smart-kitchen")` ו-`mcp.run(transport="stdio")` |
| לפחות 3 כלים עם שמות ברורים | 19 כלים בשמות `verb_noun`, למשל `add_product`, `analyze_kitchen` |
| description לכל כלי: מה, Use when, פרמטרים, מה חוזר | ה-docstring של כל כלי בנוי כך (Use when / Parameters / Returns / Errors), ובדיקה אוטומטית מוודאת את זה |
| Type hints + ולידציה (Pydantic) | type hints לכל פרמטר, ומודלים של Pydantic ב-`models/` בודקים כל קלט לפני הקריאה ל-service |
| שגיאות מובנות (ok / error.code / hint) | `tools/common.py`, ראי הסעיף הבא |
| הגבלת גודל תוצאות | רשימות מוגבלות ל-`limit` (ברירת מחדל 50, מקסימום 200) עם `total` ו-`truncated`; הוראות מתכון נחתכות ל-`max_chars` (ברירת מחדל 2000); רשימות בסיכום התפוגה נחתכות ל-20 |
| בלי print ל-stdout, לוגים ל-stderr | `server.py` מגדיר `logging` ל-stderr; בדיקה אוטומטית מוודאת שאין `print()` בקוד השרת |
| נבדק ב-MCP Inspector | `npx @modelcontextprotocol/inspector python server.py` |
| מחובר ל-Claude Desktop | ראי "חיבור" למטה |
| README עם קטע config להעתקה | קובץ זה, ו-`claude_desktop_config.example.json` |

## טיפול בשגיאות

כל כלי מחזיר תמיד אותו מבנה, ולעולם לא זורק חריגה:

```json
{"ok": true,  "data": { ... }}
{"ok": false, "error": {"code": "INVALID_INPUT", "message": "quantity: Input should be greater than 0", "hint": "Fix the parameters listed above and call the tool again."}}
```

קודי השגיאה: `INVALID_INPUT` (קלט לא תקין), `NOT_FOUND` (מזהה שלא קיים), `API_UNAVAILABLE` (TheMealDB לא זמין), `INTERNAL_ERROR` (תקלה לא צפויה; הפרטים נכתבים ללוג ב-stderr ולא נחשפים למודל). ה-`hint` אומר ל-Claude מה לעשות עכשיו, והוא מתקן וקורא שוב.
- פריט שדולג ברשימת הקניות (כי כבר במלאי) אינו שגיאה: מוחזר `{"added": false, "reason": "..."}`.
- תקלה ב-TheMealDB ← ייבוא מחזיר הודעה מסודרת, וחיפוש `search_recipes_online` עובר אוטומטית למתכונים השמורים. ההצעות והניתוח עובדים גם בלי אינטרנט.

## מגבלות ומה לא נעשה

- ההתאמה בודקת **נוכחות** של מרכיב ולא כמות (יש ביצים ← המתכון נחשב זמין, גם אם צריך 12).
- ההתאמה לפי שם מדויק אחרי נירמול: `chicken` במלאי לא יתאים ל-`chicken breast` במתכון. פתרון עתידי: טבלת מילים נרדפות.
- כל הנתונים באנגלית (TheMealDB באנגלית).
- מרכיבי מתכון נשמרים כטקסט חופשי (`"2 tbsp"`), לא כמספר ויחידה, כי כך ה-API מחזיר אותם.
- TheMealDB לא מספק זמן הכנה, ולכן לא ממומש סינון לפי זמן הכנה או סוג ארוחה.
- משתמש אחד, בלי הרשאות.
- תאריך התפוגה משמש לתיעדוף ולתזכורת בלבד, ואינו מבטיח שמזון בטוח.

## שדרוגים אפשריים

סריקת ברקודים, זיהוי מוצרים מתמונה, תכנון תפריט שבועי, מילים נרדפות למרכיבים, התאמה לפי כמויות.
