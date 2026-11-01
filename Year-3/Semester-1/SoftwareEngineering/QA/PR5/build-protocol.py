"""Builds Протокол_ПР5_d3Par1.docx — unit tests of the energy module (UAVS-19).

Listings are read from the real source files and test-run.txt, so the protocol always
shows the code and the coverage of the last `pytest --cov` run.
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


def table(headers, rows, widths, size=11, center=(), title=None):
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
            if v.startswith(("assert", "pytest.", "@pytest", "Mock(", ".assert", "with ", "FakeEventLog", "StubNavigator")):
                run.font.name = MONO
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

# ---------------------------------------------------------------- title page
for line in ["Міністерство освіти і науки України", "Національний технічний університет України",
             "«Київський політехнічний інститут ім. І. Сікорського»",
             "Кафедра інженерії програмного забезпечення в енергетиці"]:
    para(line, C)
for _ in range(6):
    para(align=C)
para("Практична робота № 5", C, 18, bold=True)
para("з курсу: «Компоненти програмної інженерії. Частина 4. Якість та тестування "
     "програмного забезпечення»", C)
para(align=C)
para("Тема: «Модульне тестування програмного коду»", C, bold=True)
para("Модуль керування енергією агента БПЛА (історія UAVS-19)", C)
for _ in range(6):
    para(align=C)
for line in ["Виконав:", "студент 3-го курсу", "d3Par1",
             "Перевірив:", "доц., к.т.н. Варава І.А."]:
    para(line, R)
for _ in range(5):
    para(align=C)
para("Київ 2026", C)
doc.paragraphs[-1].runs[0].add_break(WD_BREAK.PAGE)

# ---------------------------------------------------------------- 1. module
doc.add_heading("1. Обраний програмний модуль", level=1)
para("Для модульного тестування обрано модуль uav_swarm/energy.py командного проєкту — керування "
     "енергією агента БПЛА (історія UAVS-19, яку розробляю я). Модуль витрачає заряд пропорційно "
     "пройденій відстані, на початку кожного кроку перевіряє поріг і повертає агента на базу, "
     "заряджає його та відновлює місію. Значення параметрів (0,5 % на одиницю відстані, поріг "
     "20 %, зарядка 10 % за крок до 100 %) закривають дефекти вимог BR-AG-01 і UAVS-44, "
     "знайдені в практичній роботі № 4.")
table(["Клас", "Відповідальність"], [
    ["State", "Стани агента: IDLE, FLYING, RETURNING, CHARGING"],
    ["EnergyConfig", "Незмінні параметри енергоспоживання з перевіркою допустимих значень"],
    ["Battery", "Рівень заряду: витрата, зарядка, межі 0–100 %"],
    ["EnergyManager", "Логіка станів: політ, повернення на базу, зарядка, продовження місії"],
    ["Navigator, EventLog", "Інтерфейси залежностей (Protocol): рух агента та журнал моделі"],
], [4.0, 12.5], title="Таблиця 1.1 — Склад модуля")
para("EnergyManager залежить від навігатора, тобто від коду руху з історії UAVS-18, який розробляє "
     "інший учасник команди і який ще не реалізовано, та від журналу подій моделі. Тому модуль "
     "тестується ізольовано: обидві залежності в тестах замінено тестовими двійниками. "
     "Повний код модуля наведено в додатку А.")

# ---------------------------------------------------------------- 2. tools
doc.add_heading("2. Інструменти", level=1)
table(["Інструмент", "Версія", "Призначення"], [
    ["Python", "3.12.10", "Мова реалізації модуля"],
    ["pytest", "9.2.0", "Фреймворк модульного тестування: тести-функції, assert, параметризація"],
    ["unittest.mock", "stdlib", "Створення mock-об'єктів і шпигунів (spy)"],
    ["pytest-cov / coverage.py", "7.1.0 / 7.17.0", "Вимірювання покриття рядків і гілок, звіти в "
                                                   "терміналі та HTML"],
], [4.3, 2.8, 9.4], center=(1,), title="Таблиця 2.1 — Інструменти тестування")
listing("Налаштування pytest і coverage (pyproject.toml)", src("pyproject.toml"))
para("Покриття вимірюється з урахуванням гілок (branch = true). З підрахунку виключено тіла "
     "методів інтерфейсів Protocol (рядки «...»): вони не містять виконуваного коду.")

# ---------------------------------------------------------------- 3. tests
doc.add_heading("3. Модульні тести", level=1)
para(f"Тести розміщено в двох файлах: test_battery.py перевіряє класи без залежностей, "
     f"test_energy_manager.py — EnergyManager із тестовими двійниками. Разом з параметризованими "
     f"варіантами виконується {passed} тестів. Граничні значення взято з тест-кейсів ПР3: поріг "
     "рівно 20 % і 19,999 % (TC-AG-06), повний цикл повернення та зарядки (TC-AG-07), некоректні "
     "параметри (TC-AG-09).")
doc.add_heading("3.1. Типи перевірок assert", level=2)
table(["Тип перевірки", "Приклад", "Де використано"], [
    ["Рівність", "assert battery.level == 100.0", "test_new_battery_is_full та ін."],
    ["Тотожність об'єкта", "assert manager.state is State.FLYING", "тести EnergyManager"],
    ["Наближене порівняння дійсних чисел", "pytest.approx(expected)", "витрата заряду, цикл зарядки"],
    ["Очікуваний виняток з текстом", "with pytest.raises(ValueError, match=...)", "некоректні рівень, "
                                                                                  "відстань, конфігурація"],
    ["Належність", "assert call(BASE) not in ...call_args_list", "поріг повернення, шпигун"],
    ["Тип об'єкта", "assert isinstance(config, EnergyConfig)", "конфігурація за замовчуванням"],
    ["Умова над колекцією", "assert all(s is State.CHARGING for s in ...)", "цикл зарядки"],
    ["Перевірки викликів mock", ".assert_called_once_with(TARGET), .assert_not_called(), "
                                ".assert_called_with(None), .assert_any_call(...)", "тести з mock і spy"],
    ["Кількість і порядок викликів", "assert spy.record.call_count == 1", "журнал, навігатор"],
], [4.2, 7.3, 5.0], size=10.5, title="Таблиця 3.1 — Використані типи перевірок")
doc.add_heading("3.2. Тестові двійники", level=2)
table(["Двійник", "Вид", "Що замінює і навіщо"], [
    ["FakeEventLog", "Fake", "Журнал моделі: робоча спрощена реалізація в пам'яті; тест перевіряє "
                             "записані події"],
    ["StubNavigator", "Stub", "Навігатор UAVS-18: повертає заздалегідь задані позиції та відстані, "
                              "щоб відтворити маршрут TC-AG-07 без коду руху"],
    ["Mock(spec=Navigator)", "Mock", "Навігатор: перевіряє, які виклики set_destination і move зробив "
                                     "модуль (перевірка поведінки)"],
    ["Mock(wraps=FakeEventLog())", "Spy", "Журнал: фіксує виклики record з аргументами й водночас "
                                          "передає їх справжньому фейку"],
], [5.2, 1.8, 9.5], size=10.5, center=(1,), title="Таблиця 3.2 — Використані тестові двійники")
para("Stub і fake дають змогу перевіряти стан модуля після дії, mock і spy — взаємодію модуля із "
     "залежностями. Параметр spec у Mock гарантує, що тест не викличе метод, якого немає в "
     "інтерфейсі Navigator.")
doc.add_heading("3.3. Лістинги тестів", level=2)
listing("Тестові двійники (tests/doubles.py)", src("tests/doubles.py"))
listing("Тести Battery та EnergyConfig (tests/test_battery.py)", src("tests/test_battery.py"))
listing("Тести EnergyManager (tests/test_energy_manager.py)", src("tests/test_energy_manager.py"))

# ---------------------------------------------------------------- 4. results and coverage
doc.add_heading("4. Результати виконання та покриття коду", level=1)
para("Тести запущено командою «python -m pytest --cov --cov-report=term-missing --cov-report=html». "
     f"Усі {passed} тестів пройдено.")
listing("Результат запуску тестів і звіт покриття", run_log, size=7)
table(["Показник", "Значення"], [
    ["Тестів виконано / пройдено", f"{passed} / {passed}"],
    ["Операторів у модулі / виконано", "95 / 95"],
    ["Гілок / покрито", "30 / 30, частково покритих — 0"],
    ["Покриття операторів", "100 %"],
    ["Покриття гілок", "100 %"],
    ["Виключено з підрахунку", "14 рядків інтерфейсів Protocol"],
], [8.0, 8.5], title="Таблиця 4.1 — Тестове покриття модуля uav_swarm/energy.py")
figure(HERE / "screenshots" / "coverage-index.png", "HTML-звіт coverage.py: зведене покриття")
figure(HERE / "screenshots" / "coverage-energy-top.png", "HTML-звіт coverage.py для energy.py: "
                                                         "виконані рядки позначено зеленим", width=14.0)

doc.add_heading("Висновки", level=1)
para(f"Для модуля керування енергією агента БПЛА розроблено {passed} модульних тестів на pytest. "
     "У тестах використано дев'ять типів перевірок: рівність, тотожність, наближене порівняння, "
     "очікуваний виняток, належність, тип об'єкта, умову над колекцією та перевірки викликів mock. "
     "Залежності модуля замінено чотирма тестовими двійниками — fake, stub, mock і spy, — тому "
     "модуль протестовано до того, як реалізовано код руху агента.")
para("Покриття, виміряне pytest-cov, становить 100 % операторів і 100 % гілок. Високе покриття не "
     "гарантує відсутності дефектів, але показує, що кожна гілка логіки станів виконалась хоча б "
     "в одному тесті з перевіреним результатом.")

doc.add_heading("Додаток А. Код модуля uav_swarm/energy.py", level=1)
listing("Модуль керування енергією агента (uav_swarm/energy.py)", src("uav_swarm/energy.py"))

out = HERE / "Протокол_ПР5_d3Par1.docx"
doc.save(out)
print(f"{out.name}: {passed} tests, {LISTING[0]} listings, {FIG[0]} figures")
