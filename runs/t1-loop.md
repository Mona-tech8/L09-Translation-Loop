# Translation Loop Run — `t1.txt` (Version A)

## Experiment Metadata

- **Source file:** `texts/t1.txt`
- **Prompt version:** Version A (minimal)
- **Model identifier (consistent across all three hops):** `gemini-4-hydrogen-medium` (`Gemini Hydrogen (Medium)`)
- **Agent discovery config:** `.agents/agents.json` (`entries: [{"path": "agents"}]`)
- **Session isolation:** Three independent `agy` CLI invocations without `--continue` or `--resume`, each receiving only the previous hop's output text; workspace/file/shell/web tools disabled via `tools: []`.

### Executed Commands & Session Records

| Hop | Direction | Agent | Model | Conversation ID | Turns | Command |
| :--- | :--- | :--- | :--- | :--- | :---: | :--- |
| 1 | EN → FR | `translator-fr` | `gemini-4-hydrogen-medium` | `2ff338d0-4387-445c-84e8-d38afb4584a3` | 1 | `agy --agent translator-fr --model gemini-4-hydrogen-medium --output-format json --disable-slash-commands -p "<texts/t1.txt>"` |
| 2 | FR → HE | `translator-he` | `gemini-4-hydrogen-medium` | `549d0289-9616-4baf-aa49-5e70678a18ff` | 1 | `agy --agent translator-he --model gemini-4-hydrogen-medium --output-format json --disable-slash-commands -p "<Hop 1 French output>"` |
| 3 | HE → EN (blind) | `translator-en` | `gemini-4-hydrogen-medium` | `fafdc3b2-7118-498e-9364-aaba81190831` | 1 | `agy --agent translator-en --model gemini-4-hydrogen-medium --output-format json --disable-slash-commands -p "<Hop 2 Hebrew output>"` |

---

## 1. Original English Text (`texts/t1.txt`)

This study investigates the pedagogical efficacy of generative artificial intelligence tutoring systems in undergraduate computer science courses. Using a randomized controlled design across four universities, we evaluated whether adaptive feedback enhances conceptual retention without eroding independent problem-solving skills. Results indicate a statistically significant improvement in formative assessment scores among students receiving scaffolded AI hints compared to static documentation. However, qualitative analysis reveals persistent over-reliance risks when algorithmic explanations lack metacognitive prompts. We conclude that human-in-the-loop instructional frameworks remain essential for equitable, rigorous higher education.

## 2. French Translation (Hop 1 — `translator-fr`, Independent CLI Session)

Cette étude examine l'efficacité pédagogique des systèmes de tutorat par intelligence artificielle générative dans les cours d'informatique de premier cycle. À l'aide d'un protocole contrôlé randomisé mené dans quatre universités, nous avons évalué si la rétroaction adaptative améliore la rétention conceptuelle sans éroder les compétences de résolution autonome de problèmes. Les résultats indiquent une amélioration statistiquement significative des scores aux évaluations formatives chez les étudiants recevant des indices progressifs de l'IA par rapport à une documentation statique. Toutefois, l'analyse qualitative révèle des risques persistants de dépendance excessive lorsque les explications algorithmiques manquent d'incitations métacognitives. Nous concluons que les cadres pédagogiques intégrant l'humain dans la boucle demeurent essentiels pour un enseignement supérieur équitable et rigoureux.

## 3. Hebrew Translation (Hop 2 — `translator-he`, Independent CLI Session)

מחקר זה בוחן את היעילות הפדגוגית של מערכות חונכות מבוססות בינה מלאכותית יוצרת בקורסים לתואר ראשון במדעי המחשב. באמצעות מערך מבוקר אקראי שנערך בארבע אוניברסיטאות, הערכנו האם משוב מסתגל משפר את שימור המושגים מבלי לשחוק את מיומנויות פתרון הבעיות העצמאי. התוצאות מצביעות על שיפור מובהק סטטיסטית בציוני ההערכות המעצבות בקרב סטודנטים שקיבלו רמזים הדרגתיים מהבינה המלאכותית בהשוואה לתיעוד סטטי. עם זאת, הניתוח האיכותני חושף סיכונים מתמשכים של תלות יתר כאשר להסברים האלגוריתמיים חסרות הכוונות מטא-קוגניטיביות. אנו מסיקים כי מסגרות פדגוגיות המשלבות את האדם בלולאה נותרות חיוניות להשכלה גבוהה הוגנת וקפדנית.

## 4. Blind Back-Translation into English (Hop 3 — `translator-en`, Independent CLI Session)

This study examines the pedagogical effectiveness of generative AI-based tutoring systems in undergraduate computer science courses. Using a randomized controlled design conducted across four universities, we evaluated whether adaptive feedback improves concept retention without eroding independent problem-solving skills. The results indicate a statistically significant improvement in formative assessment scores among students who received progressive AI hints compared to static documentation. However, qualitative analysis reveals persistent risks of over-reliance when algorithmic explanations lack metacognitive guidance. We conclude that human-in-the-loop pedagogical frameworks remain essential for equitable and rigorous higher education.

## 5. Same-Session Back-Translation into English (Main Session, With Original Text in Context)

This study examines the pedagogical efficacy of generative artificial intelligence tutoring systems in undergraduate computer science courses. Using a randomized controlled design conducted across four universities, we evaluated whether adaptive feedback enhances conceptual retention without eroding independent problem-solving skills. Results indicate a statistically significant improvement in formative assessment scores among students receiving scaffolded AI hints compared to static documentation. However, qualitative analysis reveals persistent over-reliance risks when algorithmic explanations lack metacognitive prompts. We conclude that human-in-the-loop instructional frameworks remain essential for equitable, rigorous higher education.
