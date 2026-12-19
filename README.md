# מעגל תרגום שמוכיח את עצמו — L09

פרויקט מעבדה לקורס **L09 — Translation Loop and AI Evaluations** (אוניברסיטת בר-אילן), שהותאם מ-Claude Code להרצה מלאה, אוטומטית ומבודדת באמצעות **Antigravity CLI (`agy`)** בסביבת Windows.

הדוח המחקרי המסכם מופיע ב-[evals.md](evals.md).

---

## 1. מטרות הפרויקט

1. בניית מעגל תרגום רב-שלבי (**English → French → Hebrew → English**) שבו כל שלב מבוצע בסשן CLI חדש, מבודד וחסר-היסטוריה, ללא כלים לקריאת קבצים (`tools: []`), למניעת **Context Leakage**.
2. בחינת חסינות הצינור לרעש קלט דטרמיניסטי ברמת תווים (`char`) וברמת מילים (`word`) בעוצמות `0%`, `20%` ו-`40%`.
3. השוואה אמפירית בין שלושה סוגי מדדי איכות: דמיון מחרוזות (**Levenshtein**), דמיון סמנטי מבוסס שיכונים (**MiniLM Cosine Similarity**), ושיפוט עיוור באמצעות מודל שפה חזק יותר (**LLM-as-a-Judge**).
4. כיול מדדי ההערכה מול תוויות ייחוס באמצעות מטריצות בלבול וניתוח False Positives / False Negatives.
5. ביצוע ניסוי **A/B מזווג** (פרומפט מינימלי A מול פרומפט מובנה B) ובדיקת מובהקות סטטיסטית בעזרת מבחן פרמוטציות חד-צדדי.

---

## 2. דרישות התקנה ושחזור (Windows, `uv`, Python, Antigravity CLI)

### דרישות מוקדמות
- **מערכת הפעלה:** Windows (PowerShell 5.1+ עם קידוד UTF-8).
- **`uv`:** מותקן וזמין ב-`PATH` (בניסוי נעשה שימוש ב-`uv 0.13.9`).
- **Python 3.12:** מותקן מקומית (בניסוי נעשה שימוש ב-`CPython 3.12.6`).
- **Antigravity CLI (`agy`):** מותקן ומאומת (`agy login`, ניתן לוודא זמינות עם `agy models` ו-`agy agents`). אין צורך במפתחות API חיצוניים נוספים.

### הקמת סביבה ושחזור הניסוי

```powershell
# 1. יצירת סביבה וירטואלית Python 3.12 והתקנת תלויות
uv venv .venv --python 3.12
uv pip install --python .venv\Scripts\python.exe -r requirements.txt

# 2. אימות זיהוי הסוכנים והמודלים ב-Antigravity CLI
agy agents
agy models

# 3. הדגמת מחולל הרעש (שלב 5)
.venv\Scripts\python.exe noise.py texts\t4.txt --type char --level 0.2 --seed 42
.venv\Scripts\python.exe noise.py texts\t4.txt --type word --level 0.2 --seed 42

# 4. בדיקה עצמית של כלי ההערכה המקומיים (שלב 6)
.venv\Scripts\python.exe judge_tools.py texts\t1.txt texts\t1.txt

# 5. הרצת ניסוי מלא לגרסה A ולגרסה B (כולל שמירה הדרגתית ו-Resume בטוח)
.venv\Scripts\python.exe run_loop.py --version A --workers 4
.venv\Scripts\python.exe run_loop.py --version B --workers 4

# 6. יצירת גרף הרעש, מטריצות הבלבול וניתוח ה-A/B הסטטיסטי
.venv\Scripts\python.exe plot.py --version A
.venv\Scripts\python.exe confusion.py
.venv\Scripts\python.exe ab_test.py
```

### מזהי מודלים קבועים לאורך כל הניסוי

| תפקיד | מזהה מודל מדויק | הערות |
| :--- | :--- | :--- |
| **מתרגמים (`translator-fr`, `translator-he`, `translator-en`)** | `gemini-4-hydrogen-medium` | קבוע בכל שלוש הקפיצות ובשתי הגרסאות (A ו-B) |
| **שופט עיוור (`judge`)** | `gemini-4-neon-high` | מודל חשיבה חזק יותר; קבוע לאורך A ו-B |
| **שיכון סמנטי מקומי (`judge_tools.py`)** | `paraphrase-multilingual-MiniLM-L12-v2` | טעינה מקומית עם נרמול וקטורים (384 ממדים) |

---

## 3. מבנה תיקיות הפרויקט

```text
C:/BIU/L09/
├── .agents/
│   └── agents.json               # רישום סוכני Antigravity מתוך agents/
├── agents/
│   ├── translator-fr.md          # סוכן תרגום EN -> FR (tools: [])
│   ├── translator-he.md          # סוכן תרגום FR -> HE (tools: [])
│   ├── translator-en.md          # סוכן תרגום HE -> EN (tools: [])
│   └── judge.md                  # שופט עיוור (tools: [], JSON מובנה 0–5)
├── texts/
│   ├── t1.txt                    # תקציר אקדמי (84 מילים)
│   ├── t2.txt                    # ידיעה עיתונאית (83 מילים)
│   ├── t3.txt                    # שיחה לא-פורמלית עתירת ניבים (87 מילים)
│   └── t4.txt                    # קטע עובדתי: שמות, מספרים, תאריך ושלילות (79 מילים)
├── versions/
│   ├── A/                        # פרומפטים מינימליים — גרסה A
│   │   ├── translator-fr.md
│   │   ├── translator-he.md
│   │   └── translator-en.md
│   ├── B/                        # פרומפטים מובנים (ROLE/TASK/FORMAT) — גרסה B
│   │   ├── translator-fr.md
│   │   ├── translator-he.md
│   │   └── translator-en.md
│   └── judge.md                  # נוסח הפרומפט הקבוע של השופט
├── runs/
│   ├── t1-loop.md                # תיעוד שלב 4: 5 גרסאות והדגמת Context Leakage
│   ├── noise-demo.md             # הדגמות noise.py ובדיקות דטרמיניזם
│   ├── log-A.jsonl               # 20 לולאות (80 קריאות) מלאות לגרסה A
│   └── log-B.jsonl               # 20 לולאות (80 קריאות) מלאות לגרסה B
├── results/
│   ├── judge-selftest.md         # תוצאות בדיקה עצמית ORIG vs R1 / R3
│   ├── A.csv                     # טבלת תוצאות גרסה A (20 שורות ייחודיות)
│   ├── B.csv                     # טבלת תוצאות גרסה B (20 שורות ייחודיות)
│   ├── noise-A.png               # גרף חסינות לרעש — גרסה A
│   ├── analysis-A.md             # ניתוח ממצאי גרסה A
│   ├── human.csv                 # 10 מקרים עיוורים (seed=1) + תוויות ייחוס מסויעות-AI
│   ├── confusion.png             # גרף מטריצות בלבול (שופט מול Cosine >= 0.85)
│   ├── confusion.md              # ניתוח מטריצות בלבול ו-False Positives
│   ├── ab-comparison.png         # גרף השוואה מזווגת גרסה A מול גרסה B
│   └── ab.md                     # מבחן פרמוטציות מזווג ומסקנות A/B
├── screenshots/                  # 16 צילומי מסך אמיתיים ב-5 נקודות ביקורת
├── noise.py                      # מחולל רעש דטרמיניסטי (stdlib בלבד, 131 שורות)
├── judge_tools.py                # מדדי Levenshtein ו-MiniLM Cosine (PEP 723, 113 שורות)
├── loop_helpers.py               # מודול עזר להרצת CLI, שמירה אטומית ופרסור JSON
├── run_loop.py                   # מריץ ניסוי אוטומטי לגרסאות A/B (124 שורות)
├── plot.py                       # מחולל גרף חסינות לרעש (noise-A.png)
├── confusion.py                  # מחשב מטריצות בלבול ומפיק confusion.png / confusion.md
├── ab_test.py                    # מבחן פרמוטציות מזווג ומפיק ab-comparison.png / ab.md
├── evals.md                      # דוח ההערכה המחקרי המסכם (~עמוד אחד)
├── README.md                     # תיעוד מקיף זה
├── requirements.txt              # תלויות Python מקובעות גרסה
└── .gitignore                    # החרגת .venv, caches, אישורים ומפתחות מ-Git
```

---

## 4. סקירת 12 שלבי התרגיל

1. **שלב 1 — הקמת פרויקט:** יצירת מבנה התיקיות, סביבת Python 3.12 באמצעות `uv`, התקנת `sentence-transformers`, `rapidfuzz`, `matplotlib`, `numpy`, `pandas`, הורדה ואימות שיכון ממשי של `paraphrase-multilingual-MiniLM-L12-v2` (`MODEL READY`), יצירת [requirements.txt](requirements.txt), [.gitignore](.gitignore) ואתחול Git.
2. **שלב 2 — יצירת 4 טקסטים באנגלית:** כתיבה ואימות תכנותי של אורכי המילים (60–100) ב-[texts/t1.txt](texts/t1.txt)–[texts/t4.txt](texts/t4.txt) בארבעה ז'אנרים מאתגרים לתרגום.
3. **שלב 3 — הגדרת סוכני תרגום ומיפוי CLI:** יצירת [agents/translator-fr.md](agents/translator-fr.md), [agents/translator-he.md](agents/translator-he.md), [agents/translator-en.md](agents/translator-en.md), שמירת פרומפטי גרסה A ב-[versions/A/](versions/A/), ואימות דגלי ההרצה הלא-אינטראקטיביים של `agy` (`-p`, `--agent`, `--model`, `--output-format json`, `--disable-slash-commands`).
4. **שלב 4 — מעגל תרגום מבודד והדגמת Context Leakage:** רישום הסוכנים ב-[.agents/agents.json](.agents/agents.json), אימות השבתת כלי קבצים/מעטפת (`tools: []`), הרצת שלוש קפיצות בלתי תלויות על `t1.txt` והשוואה מול תרגום חוזר באותו סשן ([runs/t1-loop.md](runs/t1-loop.md)).
5. **שלב 5 — מחולל רעש דטרמיניסטי:** מימוש [noise.py](noise.py) (131 שורות, ספרייה תקנית בלבד) לרעש תווים ומילים, הדגמות ב-`20%` ו-`40%` (`seed=42`) ואימות דטרמיניזם ([runs/noise-demo.md](runs/noise-demo.md)).
6. **שלב 6 — כלי הערכה מקומיים:** מימוש [judge_tools.py](judge_tools.py) (113 שורות, מטא-דאטה PEP 723) למדדי Levenshtein ו-MiniLM Cosine, ובדיקה עצמית על `ORIG` מול `R1` ו-`R3` ([results/judge-selftest.md](results/judge-selftest.md)).
7. **שלב 7 — שופט עצמאי עיוור:** יצירה ורישום של [agents/judge.md](agents/judge.md) ו-[versions/judge.md](versions/judge.md) עם `gemini-4-neon-high`, סולם `0–5` ופלט JSON מובנה, ואימות זיהוי שינוי השם והיפוך השלילה על `ORIG vs R3` (`score=2`, `names_ok=false`, `negation_ok=false`).
8. **שלב 8 — ניסוי אוטומטי מלא לגרסה A:** כתיבת [run_loop.py](run_loop.py) (124 שורות) ו-[loop_helpers.py](loop_helpers.py), הרצת smoke test ולאחר מכן השלמת 20 לולאות (80 קריאות מבודדות) עם שמירה הדרגתית ל-[runs/log-A.jsonl](runs/log-A.jsonl) ו-[results/A.csv](results/A.csv).
9. **שלב 9 — ויזואליזציה וניתוח גרסה A:** יצירת [plot.py](plot.py), הפקת [results/noise-A.png](results/noise-A.png) וניתוח מפורט ב-[results/analysis-A.md](results/analysis-A.md).
10. **שלב 10 — מטריצות בלבול וכיול מדדים:** דגימה עיוורת של 10 מקרים מגרסה A (`seed=1`) ב-[results/human.csv](results/human.csv), רישום תוויות הייחוס מסויעות-ה-AI, מימוש [confusion.py](confusion.py) והפקת [results/confusion.png](results/confusion.png) ו-[results/confusion.md](results/confusion.md).
11. **שלב 11 — הנדסת פרומפט גרסה B ומבחן A/B מזווג:** כתיבת הפרומפטים המובנים ב-[versions/B/](versions/B/), הרצת 20 לולאות זהות ([runs/log-B.jsonl](runs/log-B.jsonl), [results/B.csv](results/B.csv)), מימוש [ab_test.py](ab_test.py) והפקת [results/ab.md](results/ab.md) ו-[results/ab-comparison.png](results/ab-comparison.png).
12. **שלב 12 — דוח מסכם והכנה להגשה:** כתיבת [evals.md](evals.md) ו-`README.md` בעברית אקדמית, ביקורת טוקנים (10/90), ואימות שלמות, קישורים, צילומי מסך ואבטחת מידע לפני דחיפה ל-GitHub.

---

## 5. תוצאות אמיתיות וניתוח מרכזי

### השוואת מדדי בסיס ורעש — גרסה A מול גרסה B (20 זוגות מזווגים)

| מדד | ממוצע A | ממוצע B | הפרש ממוצע (`B − A`) | סטיית תקן הפרשים | גודל אפקט (`d_z`) | ערך `p` (חד-צדדי, 10,000 היפוכים, `seed=0`) | מובהק ($\alpha=0.05$)? |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`judge_score` (0–5)** | 3.4000 | 3.3500 | -0.0500 | 0.2236 | -0.2236 | 1.0000 | לא |
| **`cosine_sim` (0–1)** | 0.7768 | 0.7675 | -0.0092 | 0.0199 | -0.4639 | 0.9789 | לא |
| `levenshtein_sim` *(משלים)* | 0.7247 | 0.7135 | -0.0112 | 0.0339 | -0.3311 | 0.9208 | לא |

- **חסינות לרעש:** רעש מילים גרם לקריסה סמנטית חדה (`meaning_preserved = 0/4` כבר ב-`20%`, ממוצע שופט `2.00` ב-`20%` ו-`1.50` ב-`40%`), בעוד שברעש תווים המודל הצליח לשחזר כתיב משובש ושמר על `Cosine > 0.91` גם ב-`40%` — למעט פגיעות חוזרות בשמות פרטיים דלי-הקשר.
- **מבחן A/B:** לא הוכח שיפור מובהק של גרסה B על פני גרסה A (`p > 0.05` בשני המדדים; `19/20` תיקו בציון השופט). בפרט, גרסה A כבר הגיעה לתקרה (`5/5`) בכל ארבעת טקסטי הבסיס הנקיים, והנחיית האיסור על שחזור עובדות חסרות בגרסה B לא יכלה להציל קלטים שהוחלפו במילים זרות.
- **ביקורת טוקנים (160 קריאות):** `569,477` טוקנים (`75.46%`) לתרגום לעומת `185,228` טוקנים (`24.54%`) לשיפוט; `cost_usd` מתועד כ-`null` כי אינו זמין בפלט `agy`.

---

## 6. חמש נקודות הביקורת — צילומי מסך ותובנות

### נקודת ביקורת 1 — מעגל תרגום עצמאי והמחשת Context Leakage (שלב 4)

![רישום וזיהוי סוכני תרגום](screenshots/01a-agents.png)
![פלט קפיצות התרגום חלק 1](screenshots/01b-1.png)
![פלט קפיצות התרגום חלק 2](screenshots/01b-2.png)
![השוואת תרגום חוזר עיוור מול אותו סשן](screenshots/01c-comparison.png)
![הסבר Context Leakage](screenshots/01d-context-leakage.png)

**הסבר ותובנה:** חמשת הצילומים מתעדים את רישום שלושת המתרגמים כסוכני Antigravity מנותקי-כלים (`tools: []`), את שלוש הקפיצות העצמאיות (לכל אחת `conversation_id` שונה ו-`num_turns: 1`), ואת ההשוואה הישירה בין התרגום החוזר העיוור (גרסה 4) לתרגום באותו סשן (גרסה 5). בעוד שהקפיצה העיוורת חשפה 11 סטיות ובהן אובדן מונחים פדגוגיים (`scaffolded AI hints` ← `progressive AI hints`, `metacognitive prompts` ← `metacognitive guidance`), התרגום באותו סשן "תיקן" אותם בחשאי בזכות נוכחות טקסט המקור בהיסטוריית השיחה — הדגמה מוחשית לכך שהערכה ללא בידוד סשנים יוצרת אשליית נאמנות.

---

### נקודת ביקורת 2 — בדיקה עצמית של כלי ההערכה `judge_tools.py` (שלב 6)

![טבלת בדיקה עצמית judge_tools](screenshots/02-judge-selftest.png)
![הסבר כשל מדד תווים מול סמנטיקה](screenshots/02b-judge-explanation.png)

**הסבר ותובנה:** הצילומים מציגים את הבדיקה העצמית על המשפט `ORIG` מול הפרפרזה הנאמנה `R1` ומול המשפט המעוות `R3` (שינוי שם `Cohen → Kahn`, השמטת שלילה `did not approve → approved`, והיפוך קשר סיבתי `because → although`). מדד Levenshtein דירג בטעות את `R3` השגוי **גבוה יותר** (`0.759494`) מ-`R1` הנכון (`0.734177`), כיוון ששינויי שלילה ושמות פרטיים דורשים מעט תווים בלבד. לעומת זאת, שיכוני MiniLM הבחינו בחדות בין השניים (`0.983826` ל-`R1` מול `0.684516` ל-`R3` — קפיצה של כמעט פי 20 במרחק הקוסינוס).

---

### נקודת ביקורת 3 — תוצאות ניסוי גרסה A וגרף חסינות לרעש (שלבים 8–9)

![טבלת סיכום גרסה A](screenshots/03a-aggregate.png)
![ממצאים מרכזיים בגרסה A](screenshots/03b-findings.png)
![גרף חסינות לרעש גרסה A](screenshots/03c-noise-graph.png)

*(קובץ הגרף הישיר: [results/noise-A.png](results/noise-A.png))*

**הסבר ותובנה:** הצילומים והגרף הדו-פאנלי מדגימים פער דרמטי בין שני סוגי הרעש על פני 20 ריצות גרסה A: ברעש תווים (פאנל שמאלי) העקומות נשארות גבוהות יחסית גם ב-`40%` (`Cosine=0.92`, `Levenshtein=0.81`, `Judge/5=0.80`) הודות ליכולת השלמת-הקשר של מודל השפה. לעומת זאת, ברעש מילים (פאנל ימני) כל המדדים צונחים בתלילות (`Judge/5` נופל מ-`1.00` ל-`0.40` ב-`20%` ול-`0.30` ב-`40%`, ו-`Cosine` יורד ל-`0.42`), בעוד ש-Levenshtein נותר גבוה באופן מלאכותי (`0.54`) בזכות מילות השלד הלא-משובשות.

---

### נקודת ביקורת 4 — מטריצות בלבול וניתוח False Positives (שלב 10)

![טבלת מדדי הסכמה](screenshots/04a-evaluation.png)
![גרף מטריצות בלבול](screenshots/04b-confusion.png)
![ניתוח טעויות ו-False Positive](screenshots/04c-error-analysis.png)

*(קובץ הגרף הישיר: [results/confusion.png](results/confusion.png))*

**הסבר ותובנה:** בהשוואה על 10 מקרים עיוורים (`seed=1`) מול תוויות הייחוס מסויעות-ה-AI, סף Cosine של `0.85` השיג דיוק `0.8000` בלבד (`Precision=0.6667`, `Recall=0.6667`) ויצר **False Positive** קריטי במקרה `t2__char__0.4`: ה-Cosine נותר `0.9655` אך בפועל שמה של המנהלת שובש (`Sarah Miller → Ida Miller`) ו-`educators` התחלף ב-`students`. בנוסף נצפה **False Negative** ב-`t3__char__0.4` (`Cosine=0.7685` אף שהמשמעות השיחתית נשמרה). השופט העצמאי הגיע ל-`1.0000` על פני 10 המקרים, תוך הדגשה מתודולוגית כי תוויות הייחוס הוצעו בסיוע AI ולכן אין לפרש התאמה זו כאימות אנושי בלתי תלוי.

---

### נקודת ביקורת 5 — השוואת A/B מזווגת ומבחן פרמוטציות (שלב 11)

![טבלת השוואת A/B](screenshots/05a-ab-table.png)
![מסקנות סטטיסטיות A/B](screenshots/05b-ab-conclusions.png)
![גרף השוואת גרסה A מול גרסה B](screenshots/05c-ab-graph.png)

*(קובץ הגרף הישיר: [results/ab-comparison.png](results/ab-comparison.png))*

**הסבר ותובנה:** הגרף והטבלה מציגים תוצאה אמפירית מפוכחת וחשובה בהנדסת פרומפטים: למרות שהפרומפט המובנה של גרסה B (`ROLE / TASK / FORMAT` עם בדיקת ישויות ושלילות) נראה אינטואיטיבית עדיף על פרומפט מינימלי, המבחן הסטטיסטי המזווג (10,000 היפוכי סימן, `seed=0`, $\alpha=0.05$) הניב `p=1.0000` ל-`judge_score` ו-`p=0.9789` ל-`cosine_sim`. התוצאה אינה מוכיחה שגרסה B גרועה יותר, אלא ממחישה כי שינויי פרומפט חייבים להיבחן אמפירית תחת בקרה מזווגת, ושמודל חזק עשוי למצות את תקרת האיכות על קלטים נקיים כבר בפרומפט קצר וזול יותר בטוקנים.

---

## 7. קישורים מהירים לכל תוצרי הפרויקט

- **דוח הערכה מסכם:** [evals.md](evals.md)
- **סקריפטים:** [noise.py](noise.py) · [judge_tools.py](judge_tools.py) · [loop_helpers.py](loop_helpers.py) · [run_loop.py](run_loop.py) · [plot.py](plot.py) · [confusion.py](confusion.py) · [ab_test.py](ab_test.py)
- **טקסטי מקור:** [texts/t1.txt](texts/t1.txt) · [texts/t2.txt](texts/t2.txt) · [texts/t3.txt](texts/t3.txt) · [texts/t4.txt](texts/t4.txt)
- **פרומפטים וסוכנים:** [versions/A/](versions/A/) · [versions/B/](versions/B/) · [versions/judge.md](versions/judge.md) · [agents/](agents/) · [.agents/agents.json](.agents/agents.json)
- **לוגים מלאים:** [runs/t1-loop.md](runs/t1-loop.md) · [runs/noise-demo.md](runs/noise-demo.md) · [runs/log-A.jsonl](runs/log-A.jsonl) · [runs/log-B.jsonl](runs/log-B.jsonl)
- **נתוני CSV ודוחות:** [results/A.csv](results/A.csv) · [results/B.csv](results/B.csv) · [results/human.csv](results/human.csv) · [results/judge-selftest.md](results/judge-selftest.md) · [results/analysis-A.md](results/analysis-A.md) · [results/confusion.md](results/confusion.md) · [results/ab.md](results/ab.md)
- **גרפים:** [results/noise-A.png](results/noise-A.png) · [results/confusion.png](results/confusion.png) · [results/ab-comparison.png](results/ab-comparison.png)

---

## 8. מגבלות מתודולוגיות

1. **גודל מדגם מצומצם:** ארבעה טקסטים בלבד (`t1–t4`), עשרה מקרי ייחוס במטריצת הבלבול, והרצה אחת בלבד לכל תא בגריד (ללא ממוצע על ריצות חוזרות להערכת שונות המודל).
2. **תוויות ייחוס מסויעות-AI:** התוויות ב-[results/human.csv](results/human.csv) הוצעו בסיוע AI ואינן שיפוט אנושי עצמאי; הן עלולות לחלוק הטיות הערכה עם השופט העצמאי (`gemini-4-neon-high`) ולנפח את ההתאמה הנמדדת (`1.0000`).
3. **היעדר נתוני עלות בדולרים:** Antigravity CLI מדווח שימוש בטוקנים וזמני תגובה בלבד, ולכן `cost_usd` נרשם כ-`null` ללא אומדן או המצאה.
4. **התאמת פלטפורמה:** הניסוי בוצע על **Antigravity CLI (`agy`)** ומודלי **Gemini** (`gemini-4-hydrogen-medium` ו-`gemini-4-neon-high`) במקום Claude Code המקורי, ולכן ערכים מספריים מוחלטים עשויים להיות שונים במודלים אחרים.
