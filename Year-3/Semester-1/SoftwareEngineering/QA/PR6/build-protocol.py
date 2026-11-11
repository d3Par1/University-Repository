"""Builds Протокол_ПР6_d3Par1.docx — database and integration tests (UAVS-30, UAVS-19).

Listings are read from the real files (db/*.sql, tests/*.py, test-run.txt, mutation-run.txt),
so the protocol always shows the scripts and the results of the last run.
"""
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

HERE = Path(__file__).parent
FONT, MONO = "Times New Roman", "Consolas"
C, R, J, L = (WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.RIGHT,
              WD_ALIGN_PARAGRAPH.JUSTIFY, WD_ALIGN_PARAGRAPH.LEFT)

doc = Document()
sec = doc.sections[0]
sec.left_margin, sec.right_margin, sec.top_margin, sec.bottom_margin = Cm(3), Cm(1.5), Cm(2), Cm(2)
sec.different_first_page_header_footer = True


def set_font(style, size, bold=None):
    style.font.name, style.font.size = FONT, Pt(size)
    if bold is not None:
        style.font.bold = bold
    rpr = style.element.get_or_add_rPr()
    fonts = rpr.find(qn("w:rFonts"))
    if fonts is None:
        fonts = OxmlElement("w:rFonts")
        rpr.append(fonts)
    for a in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        fonts.set(qn(a), FONT)
    for a in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
        fonts.attrib.pop(qn(a), None)


set_font(doc.styles["Normal"], 14)
doc.styles["Normal"].paragraph_format.space_after = Pt(0)
doc.styles["Normal"].paragraph_format.line_spacing = 1.15
for name, size in (("Heading 1", 15), ("Heading 2", 14)):
    st = doc.styles[name]
    set_font(st, size, bold=True)
    st.font.color.rgb, st.font.italic = RGBColor(0, 0, 0), False
    st.paragraph_format.space_before, st.paragraph_format.space_after = Pt(12), Pt(5)
    st.paragraph_format.keep_with_next = True
set_font(doc.styles["List Bullet"], 14)
code_style = doc.styles.add_style("Code", 1)          # paragraph style: also sizes the paragraph mark
code_style.base_style = doc.styles["Normal"]
code_style.font.name, code_style.font.size = MONO, Pt(8)
code_style.element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), MONO)
code_style.paragraph_format.line_spacing, code_style.paragraph_format.space_after = 1.0, Pt(0)

footer = sec.footer.paragraphs[0]
footer.alignment = C
for kind, text in (("begin", None), (None, "PAGE"), ("separate", None), ("end", None)):
    r = footer.add_run()
    el = OxmlElement("w:fldChar" if kind else "w:instrText")
    if kind:
        el.set(qn("w:fldCharType"), kind)
    else:
        el.set(qn("xml:space"), "preserve")
        el.text = text
    r._r.append(el)


def para(text="", align=J, size=None, bold=False, after=0, indent=True, italic=False):
    p = doc.add_paragraph()
    p.alignment = align
    p.paragraph_format.space_after = Pt(after)
    if indent and align == J:
        p.paragraph_format.first_line_indent = Cm(1.25)
    if text:
        r = p.add_run(text)
        r.bold, r.italic = bold, italic
        if size:
            r.font.size = Pt(size)
    return p


def bullets(items):
    for lead, rest in items:
        p = doc.add_paragraph(style="List Bullet")
        p.alignment = J
        p.add_run(lead).bold = True
        p.add_run(rest)


def shade(cell, fill):
    shd = OxmlElement("w:shd")
    for k, v in (("w:val", "clear"), ("w:color", "auto"), ("w:fill", fill)):
        shd.set(qn(k), v)
    cell._tc.get_or_add_tcPr().append(shd)


def widths_of(t, widths):
    for row in t.rows:
        for i, w in enumerate(widths):
            row.cells[i].width = Cm(w)
    for gc, w in zip(t._tbl.tblGrid.findall(qn("w:gridCol")), widths):
        gc.set(qn("w:w"), str(round(w / 2.54 * 1440)))


def caption(text):
    p = para(text, L, 12, after=3, indent=False, italic=True)
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.keep_with_next = True


def table(headers, rows, widths, size=11, center=(), title=None, mono=()):
    if title:
        caption(title)
    t = doc.add_table(rows=1, cols=len(headers))
    t.style, t.alignment, t.autofit = "Table Grid", WD_TABLE_ALIGNMENT.CENTER, False
    for i, h in enumerate(headers):
        c = t.rows[0].cells[i]
        c.text = ""
        run = c.paragraphs[0].add_run(h)
        run.bold, run.font.size = True, Pt(size)
        c.paragraphs[0].alignment = C
        shade(c, "D9D9D9")
    for data in rows:
        cells = t.add_row().cells
        for i, v in enumerate(data):
            cells[i].text = ""
            p = cells[i].paragraphs[0]
            p.alignment = C if i in center else L
            p.paragraph_format.line_spacing = 1.0
            run = p.add_run(v)
            run.font.size = Pt(size)
            if i in mono:
                run.font.name, run.font.size = MONO, Pt(size - 1.5)
    widths_of(t, widths)
    doc.add_paragraph()


LISTING = [0]


def listing(title, text, size=8):
    """A shaded one-cell table with monospaced code; rows may break across pages."""
    LISTING[0] += 1
    caption(f"Лістинг {LISTING[0]} — {title}")
    t = doc.add_table(rows=1, cols=1)
    t.style, t.alignment, t.autofit = "Table Grid", WD_TABLE_ALIGNMENT.CENTER, False
    cell = t.rows[0].cells[0]
    shade(cell, "F5F5F5")
    lines = text.rstrip("\n").split("\n")
    for n, line in enumerate(lines):
        p = cell.paragraphs[0] if n == 0 else cell.add_paragraph()
        p.style = code_style
        run = p.add_run(line if line else " ")
        run.font.name, run.font.size = MONO, Pt(size)
        run._r.get_or_add_rPr().get_or_add_rFonts().set(qn("w:hAnsi"), MONO)
    widths_of(t, [16.5])
    doc.add_paragraph()


FIG = [0]


def figure(path, text, width=16.0):
    FIG[0] += 1
    doc.add_picture(str(path), width=Cm(width))
    doc.paragraphs[-1].alignment = C
    doc.paragraphs[-1].paragraph_format.keep_with_next = True
    para(f"Рисунок {FIG[0]} — {text}", C, 12, after=10)




src = lambda rel: (HERE / rel).read_text(encoding="utf-8")
run_log = src("test-run.txt")
passed = run_log.count(" PASSED")
per_file = {name: run_log.count(f"tests/{name}::") for name in
            ("test_schema.py", "test_constraints.py", "test_triggers.py", "test_functions.py",
             "test_procedures.py", "test_energy_journal.py")}
db_tests = passed - per_file["test_energy_journal.py"]
mutations = [line.split(": ", 1)[1].split(" - ", 1)[1] for line in src("mutation-run.txt").splitlines()
             if line[:2].strip().isdigit()]

# ---------------------------------------------------------------- title page
for line in ["Міністерство освіти і науки України", "Національний технічний університет України",
             "«Київський політехнічний інститут ім. І. Сікорського»",
             "Кафедра інженерії програмного забезпечення в енергетиці"]:
    para(line, C)
for _ in range(6):
    para(align=C)
para("Практична робота № 6", C, 18, bold=True)
para("з курсу: «Компоненти програмної інженерії. Частина 4. Якість та тестування "
     "програмного забезпечення»", C)
para(align=C)
para("Тема: «Інтеграційне тестування та тестування бази даних»", C, bold=True)
para("База даних результатів експериментів моделі рою БПЛА (історія UAVS-30)", C)
for _ in range(6):
    para(align=C)
for line in ["Виконав:", "студент 3-го курсу", "d3Par1",
             "Перевірив:", "доц., к.т.н. Варава І.А."]:
    para(line, R)
for _ in range(5):
    para(align=C)
para("Київ 2026", C)
doc.paragraphs[-1].runs[0].add_break(WD_BREAK.PAGE)

# ---------------------------------------------------------------- 1. object
doc.add_heading("1. Об'єкт тестування", level=1)
para("Об'єкт тестування — реляційна база даних результатів експериментів командного проєкту "
     "«Мультиагентна програмна система моделювання та координації групи БПЛА на основі Mesa». "
     "База потрібна для історії UAVS-30, яку розробляю я: модель запускається серіями з різними "
     "значеннями seed, а результати зводяться в таблицю порівняння двох стратегій розподілу "
     "цілей — аукціону та жадібного розподілу. У цю ж базу записується журнал подій модуля "
     "керування енергією (історія UAVS-19), протестованого в практичній роботі № 5.")
para("СУБД — PostgreSQL 17. База містить чотири таблиці, з'єднані ланцюжком «головна — "
     "підлегла»: серія експериментів, запуск, БПЛА, подія журналу. Це три зв'язки master-detail "
     "поспіль (рисунок 1, таблиця 1.1).")
figure(HERE / "diagrams" / "er-diagram.png", "Схема бази даних: experiment — run — uav — uav_event")
table(["Таблиця", "Що зберігає", "Головна таблиця", "Видалення головного запису"], [
    ["experiment", "Серія експериментів: назва, стратегія, кількість БПЛА, ліміт кроків", "—", "—"],
    ["run", "Запуск моделі в серії: seed, стан, кількість кроків, знайдені цілі", "experiment",
     "RESTRICT: серію із запусками видалити не можна"],
    ["uav", "БПЛА в запуску: номер агента, заряд, кількість зарядок, ознака розрядження", "run",
     "CASCADE: видаляється разом із запуском"],
    ["uav_event", "Подія журналу БПЛА: крок, тип події, рівень заряду", "uav",
     "CASCADE: видаляється разом із БПЛА"],
], [2.4, 6.3, 2.6, 5.2], size=10.5, title="Таблиця 1.1 — Таблиці бази даних")
para("Бізнес-логіку системи закладено в обмеження полів, тригери, функції та збережені "
     "процедури (таблиця 1.2). Саме ці правила перевіряють тести.")
table(["№", "Бізнес-правило", "Компонент БД"], [
    ["1", "Стратегія серії — лише auction або greedy; у серії від 1 до 50 БПЛА", "CHECK у таблиці experiment"],
    ["2", "У межах серії seed не повторюється, тому запуск можна відтворити", "UNIQUE run_seed_unique"],
    ["3", "Знайдених цілей не більше, ніж їх було; заряд у межах 0–100 %",
     "CHECK run_found_le_total, uav_battery_level_check"],
    ["4", "Подія low_battery обов'язково містить рівень заряду", "CHECK uav_event_low_battery_level"],
    ["5", "Завершений або аварійний запуск змінювати не можна; час завершення фіксується "
          "автоматично", "Тригер run_status_guard"],
    ["6", "У запуску не більше БПЛА, ніж задано серією", "Тригер uav_limit"],
    ["7", "Журнал приймає події лише активного запуску, у межах ліміту кроків і в "
          "хронологічному порядку", "Тригер uav_event_guard"],
    ["8", "Подія змінює стан свого БПЛА: заряд, лічильник зарядок, ознаку розрядження",
     "Тригер uav_event_apply"],
    ["9", "Успішність запуску — частка знайдених цілей у відсотках", "Функція run_success_rate"],
    ["10", "Зведена таблиця стратегій рахується лише за завершеними запусками",
     "Функція strategy_summary"],
    ["11", "Запуск створюється разом зі своїми БПЛА з повним зарядом", "Процедура start_run"],
    ["12", "Запуск завершується із записом результату; кроків не більше за ліміт серії",
     "Процедура finish_run"],
], [1.0, 9.6, 5.9], size=10.5, center=(0,), title="Таблиця 1.2 — Бізнес-правила та компоненти БД")

# ---------------------------------------------------------------- 2. tools
doc.add_heading("2. Інструменти та організація тестування", level=1)
table(["Інструмент", "Версія", "Призначення"], [
    ["PostgreSQL", "17.11", "СУБД, що тестується (образ postgres:17-alpine)"],
    ["Docker Engine", "29.9.3", "Запуск контейнера з СУБД"],
    ["Testcontainers for Python", "4.15.0", "Створює контейнер PostgreSQL на час тестів і "
                                            "видаляє його після них"],
    ["pytest", "9.2.0", "Фреймворк тестування: фікстури, параметризація, перевірки assert"],
    ["psycopg", "3.3.8", "Драйвер PostgreSQL: виконання SQL, класи помилок за кодами SQLSTATE"],
    ["Python", "3.12.10", "Мова тестів і модуля журналу"],
], [4.6, 2.2, 9.7], center=(1,), title="Таблиця 2.1 — Інструменти тестування")
para("Тести працюють зі справжньою СУБД, а не з її замінником: тригери, функції та процедури "
     "написано мовою PL/pgSQL, і виконати їх може лише PostgreSQL. Testcontainers створює "
     "контейнер на початку тестової сесії та видаляє після неї, тому сервер не треба "
     "встановлювати окремо, а кожен запуск починається з порожньої бази.")
para("Фікстура database_url (лістинг 1) запускає контейнер один раз на сесію та виконує скрипти "
     "з каталогу db за порядком імен. Фікстура db дає кожному тесту з'єднання з відкритою "
     "транзакцією, яка наприкінці тесту завжди відкочується. Тому всі тести бачать однакові "
     "початкові дані й не залежать від порядку виконання. Функція rejects (лістинг 2) виконує "
     "оператор, який база має відхилити, у точці збереження і повертає відомості про помилку: "
     "тест перевіряє не лише сам факт відмови, а й назву порушеного обмеження або текст "
     "повідомлення тригера.")
listing("Фікстури: контейнер PostgreSQL і транзакція тесту (tests/conftest.py)", src("tests/conftest.py"))
listing("Допоміжні функції та ідентифікатори початкових даних (tests/helpers.py)", src("tests/helpers.py"))

# ---------------------------------------------------------------- 3. SQL script
doc.add_heading("3. SQL-скрипт створення та наповнення бази даних", level=1)
para("Скрипт складається з трьох частин, які виконуються послідовно: таблиці з обмеженнями "
     "(лістинг 3), функції, тригери та збережені процедури (лістинг 4), початкові дані "
     "(лістинг 5).")
listing("Таблиці та обмеження (db/01_schema.sql)", src("db/01_schema.sql"))
listing("Функції, тригери та збережені процедури (db/02_logic.sql)", src("db/02_logic.sql"))
listing("Початкові дані (db/03_seed.sql)", src("db/03_seed.sql"))
para("Початкових даних рівно стільки, скільки потрібно тестам (таблиця 3.1). Запуски створено "
     "процедурою start_run і завершено процедурою finish_run, тож початкові дані проходять ті "
     "самі перевірки, що й робочі.")
table(["Дані", "Навіщо потрібні тестам"], [
    ["Дві серії — «аукціон» і «жадібний розподіл», по 3 БПЛА, ліміт 200 кроків",
     "Порівняння двох стратегій; невеликі межі для граничних значень (четвертий БПЛА, кроки 200 "
     "і 201)"],
    ["Запуски 1 і 2 (аукціон), завершені: 120 кроків і 5 цілей з 5; 160 кроків і 4 з 5",
     "Середні значення у зведеній таблиці; незмінність завершеного запуску"],
    ["Запуск 3 (жадібний), завершений: 180 кроків, 3 цілі з 5", "Другий рядок зведеної таблиці"],
    ["Запуск 4 (жадібний), активний, без подій", "Тести, що змінюють дані: події, завершення "
                                                 "запуску, обмеження полів"],
    ["Журнал БПЛА 1: low_battery, arrived_at_base, charged", "Повний цикл повернення і зарядки"],
    ["Журнал БПЛА 7: low_battery, battery_depleted", "Розряджений БПЛА у зведеній таблиці"],
    ["Подія target_reached БПЛА 2", "Подія, що не змінює стан БПЛА; каскадне видалення"],
], [8.0, 8.5], size=10.5, title="Таблиця 3.1 — Початкові дані та їх призначення")

# ---------------------------------------------------------------- 4. database tests
doc.add_heading("4. Тести бази даних", level=1)
para(f"Тести згруповано за видами компонентів бази (таблиця 4.1). Разом із параметризованими "
     f"варіантами виконується {db_tests} тестів бази даних.")
table(["Файл", "Що перевіряється", "Тестів"], [
    ["test_schema.py", "Склад таблиць, типи й обов'язковість полів, первинні ключі, ланцюжок "
                       "зовнішніх ключів і дії при видаленні, наявність функцій, процедур і "
                       "тригерів, значення за замовчуванням, початкові дані",
     str(per_file["test_schema.py"])],
    ["test_constraints.py", "Обмеження CHECK, UNIQUE, NOT NULL і зовнішні ключі з граничними "
                            "значеннями; заборона видалення серії та каскадне видалення запуску",
     str(per_file["test_constraints.py"])],
    ["test_triggers.py", "Чотири тригери: незмінність завершеного запуску, ліміт БПЛА, правила "
                         "журналу, оновлення стану БПЛА подією", str(per_file["test_triggers.py"])],
    ["test_functions.py", "Функції run_success_rate і strategy_summary: значення, округлення, "
                          "невідомий запуск, порожній результат", str(per_file["test_functions.py"])],
    ["test_procedures.py", "Процедури start_run і finish_run, їх відмови та повний життєвий "
                           "цикл запуску, де процедури, тригери й функції працюють разом",
     str(per_file["test_procedures.py"])],
], [4.0, 10.7, 1.8], size=10.5, center=(2,), mono=(0,), title="Таблиця 4.1 — Групи тестів бази даних")
para("У тестах поєднано позитивні й негативні перевірки. Для числових правил узято значення по "
     "обидва боки межі: 0, 1, 50 і 51 БПЛА; заряд −0,01, 0, 100 і 100,01 %; кроки 200 і 201 за "
     "ліміту 200; 5 і 6 знайдених цілей із 5. Негативний тест очікує конкретний клас помилки "
     "драйвера (CheckViolation, UniqueViolation, ForeignKeyViolation, NotNullViolation, "
     "RaiseException) і звіряє назву обмеження або текст повідомлення. Так видно, що спрацювало "
     "саме те правило, яке перевіряється.")
listing("Тести структури: таблиці, поля, ключі (tests/test_schema.py)", src("tests/test_schema.py"))
listing("Тести обмежень полів (tests/test_constraints.py)", src("tests/test_constraints.py"))
listing("Тести тригерів (tests/test_triggers.py)", src("tests/test_triggers.py"))
listing("Тести функцій (tests/test_functions.py)", src("tests/test_functions.py"))
listing("Тести збережених процедур (tests/test_procedures.py)", src("tests/test_procedures.py"))

# ---------------------------------------------------------------- 5. integration
doc.add_heading("5. Інтеграційне тестування модуля енергії з базою даних", level=1)
para("У практичній роботі № 5 модуль EnergyManager тестувався ізольовано: журнал подій замінював "
     "двійник FakeEventLog. Тепер журнал реалізовано класом PostgresEventLog (лістинг 11), який "
     "записує події в таблицю uav_event. Інтеграційні тести (лістинг 12) перевіряють спільну "
     "роботу коду моделі, SQL-запиту адаптера, обмежень і тригерів бази.")
para("Інтеграцію виконано знизу вгору: спочатку протестовано компоненти бази (розділ 4), потім "
     "модуль разом із базою. Рух агента (історія UAVS-18, яку розробляє інший учасник команди) "
     "ще не реалізовано, тому навігатор лишається заглушкою StubNavigator із практичної "
     "роботи № 5.")
para("Сценарій TC-AG-07 з практичної роботи № 3 (повернення з 15 % заряду, зарядка, продовження "
     "місії) дає в журналі три події на кроках 1, 2 і 11, а тригер uav_event_apply виставляє "
     "БПЛА заряд 100 % і одну зарядку. Окремо перевірено розрядження в польоті, подію від "
     "незареєстрованого агента та відмову бази приймати події завершеного запуску.")
listing("Журнал подій у PostgreSQL (uav_swarm/journal.py)", src("uav_swarm/journal.py"))
listing("Інтеграційні тести модуля енергії з базою (tests/test_energy_journal.py)",
        src("tests/test_energy_journal.py"))

# ---------------------------------------------------------------- 6. results
doc.add_heading("6. Результати тестування", level=1)
para(f"Тести запускаються командою «python -m pytest» з каталогу роботи за запущеного Docker. "
     f"Усі {passed} тестів пройдено (лістинг 13, таблиця 6.1).")
listing("Результат запуску тестів", run_log, size=7)
table(["Показник", "Значення"], [
    ["Тестів виконано / пройдено", f"{passed} / {passed}"],
    ["Тести бази даних (структура, обмеження, тригери, функції, процедури)", str(db_tests)],
    ["Інтеграційні тести модуля енергії з базою", str(per_file["test_energy_journal.py"])],
    ["Навмисних дефектів виявлено тестами", f"{len(mutations)} з {len(mutations)}"],
], [11.5, 5.0], center=(1,), title="Таблиця 6.1 — Підсумок тестування")

doc.add_heading("6.1. Перевірка чутливості тестів", level=2)
para("Те, що тести проходять на правильному скрипті, ще не доводить, що вони помітять помилку. "
     f"Тому в SQL-скрипт по черзі внесено {len(mutations)} навмисних дефектів (скрипт "
     "mutation_check.py): зсув межі на одиницю, прибране обмеження, змінену умову тригера. "
     "Після кожного дефекту тести запускалися заново. Усі дефекти виявлено (таблиця 6.2).")
DEFECTS_UA = [
    "У серії дозволено 0 БПЛА",
    "Seed може повторюватися в межах серії",
    "БПЛА не видаляються разом із запуском",
    "Приймається від'ємний заряд БПЛА",
    "Успішність рахується цілочисельним діленням",
    "Зведена таблиця враховує аварійні запуски",
    "Завершений запуск можна змінити",
    "Приймається один БПЛА понад ліміт",
    "Відхиляються дві події на одному кроці",
    "Відхиляється подія на останньому дозволеному кроці",
    "Зарядка не відновлює рівень заряду",
    "Запуск можна завершити на крок пізніше ліміту",
]
assert len(DEFECTS_UA) == len(mutations)
table(["№", "Навмисний дефект", "Тести, що його виявили"],
      [[str(n), title, tests.replace(", ", "\n")] for n, (title, tests) in
       enumerate(zip(DEFECTS_UA, mutations), 1)],
      [1.0, 5.0, 10.5], size=10.5, center=(0,), mono=(2,),
      title="Таблиця 6.2 — Навмисні дефекти та тести, що їх виявили")
para("Перший прогін цієї перевірки виявив дефект у самих тестах. Коли оператор, який база мала "
     "відхилити, виконувався успішно, блок transaction() драйвера виявлявся зовнішньою "
     "транзакцією і фіксував зміни. Дані потрапляли в наступні тести, і через один дефект "
     "падало 11 тестів замість одного. Фікстуру db виправлено: тест завжди працює всередині "
     "транзакції з примусовим відкатом (force_rollback), і тепер кожен дефект виявляють лише "
     "тести відповідного правила.")
para("Ще один дефект знайдено під час розробки тесту на подію low_battery без рівня заряду. "
     "У першій версії скрипта стан БПЛА оновлював тригер BEFORE INSERT, тому подія low_battery "
     "без рівня заряду відхилялася помилкою NOT NULL таблиці uav, а не власним обмеженням "
     "події. Тригер розділено на два: uav_event_guard перевіряє правила до вставки, "
     "uav_event_apply оновлює БПЛА після неї.")
para("Дефект № 9 виявив також інтеграційний тест: модуль енергії записує дві події на одному "
     "кроці (low_battery і battery_depleted), тому правило журналу дозволяє однакові номери "
     "кроків і забороняє лише менші.")

doc.add_heading("Висновки", level=1)
para("Для бази даних результатів експериментів моделі рою БПЛА підготовлено SQL-скрипт "
     "створення та наповнення і протестовано її компоненти: чотири таблиці з трьома зв'язками "
     "master-detail поспіль, поля та їх обмеження, чотири тригери, дві функції та дві збережені "
     f"процедури. Тести написано на pytest і виконано на справжньому PostgreSQL 17 у контейнері "
     f"Testcontainers; усі {passed} тестів пройдено.")
para("Модуль керування енергією з практичної роботи № 5 інтегровано з базою через журнал "
     "PostgresEventLog і перевірено чотирма інтеграційними тестами: події моделі проходять "
     "обмеження і тригери бази та змінюють стан БПЛА.")
para(f"Перевірка чутливості показала, що тести виявляють усі {len(mutations)} навмисно внесених "
     "дефектів. Вона ж допомогла знайти й усунути помилку ізоляції тестів: відкат транзакції "
     "після кожного тесту має бути безумовним, інакше одна помилка маскується під кілька.")

out = HERE / "Протокол_ПР6_d3Par1.docx"
doc.save(out)
print(f"{out.name}: {passed} tests, {LISTING[0]} listings, {FIG[0]} figures")
