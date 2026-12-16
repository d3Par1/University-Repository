"""Тестування прикладної програми krok_antlr.py, побудованої на аналізаторі, який згенерував ANTLR4.

Аналізатор мови Krok, згенерований з граматик ANTLR4, звіряється з незалежними реалізаціями попередніх робіт:
  1  лексер ANTLR = еталонний лексер специфікації (RGR/RGR1/tools/krok_lexer.py) на всіх прикладах програм;
  2  лексичні ситуації та помилки КП 1 (найдовший збіг, вставка ';', CE-01);
  3  синтаксичні випадки КП 2 (прийняти / відхилити);
  4  семантичні випадки КП 3 (той самий код помилки CE-NN або кількість попереджень);
  5  програми КП 5 (виведення, повідомлення RE-NN і код завершення - ті самі, що дає CLR);
  6  вирази зі змінними (обчислює інтерпретатор) = ті самі вирази з константами (обчислює семантичний аналізатор);
  7  3000 значень float (літерали і fmt.Scan): fmt.Println = найкоротший запис;
  8  коректні програми КП 3 виконуються без збоїв інтерпретатора;
  9  інтерфейс командного рядка: коди завершення 0/1/2, --tokens у форматі TestRig;
 10  ціль Java (TestRig, grun) приймає ті самі програми, що й ціль Python 3; --tokens = grun -tokens;
 11  згенерований код у gen/ відповідає граматикам (повторна генерація ANTLR4 дає ті самі файли).
Тести 10-11 потребують Java та antlr-4.13.2-complete.jar (CLASSPATH або C:\\Javalib).
"""
import contextlib, glob, importlib.util, io, os, random, re, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
KP6 = os.path.dirname(HERE)
KP = os.path.dirname(KP6)
RGR_TOOLS = os.path.join(KP, '..', 'RGR', 'RGR1', 'tools')
sys.path.insert(0, KP6)
import krok_antlr
from krok_antlr import CompileError
from KrokLexer import KrokLexer


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod                              # потрібно для @dataclass у модулі
    with contextlib.redirect_stdout(io.StringIO()):
        spec.loader.exec_module(mod)
    return mod


sys.path.insert(0, RGR_TOOLS)
refLexer = load('krok_lexer', os.path.join(RGR_TOOLS, 'krok_lexer.py'))
kp1 = None                                              # тести КП 1 виконуються під час імпорту - беремо дані з тексту
kp2 = load('kp2_tests', os.path.join(KP, 'KP2', 'tests', 'run_tests.py'))
kp3 = load('kp3_tests', os.path.join(KP, 'KP3', 'tests', 'run_tests.py'))
kp5 = load('kp5_tests', os.path.join(KP, 'KP5', 'tests', 'run_tests.py'))
shutil.rmtree(kp5.TMP, ignore_errors=True)              # тимчасовий каталог тестів КП 5 (ilasm) не потрібен

EXAMPLES = sorted(glob.glob(os.path.join(KP, 'KP1', 'tests', '*.krok')))
INVALID = sorted(glob.glob(os.path.join(KP, '..', 'RGR', 'RGR1', 'examples', 'invalid', '*.krok')))
failed = 0
total = 0


def check(group, name, cond, info=''):
    global failed, total
    total += 1
    failed += not cond
    print('{0:4} {1:>2} {2}'.format('ok' if cond else 'FAIL', group, name))
    if not cond and info:
        print('        ' + str(info).replace('\n', '\n        '))


def tokens(text):
    """Токени ANTLR (без EOF): (лексема, рядок, стовпчик з 1); вставлена ';' має лексему ';'.
    Якщо лексер завершив роботу в режимі NLSEMI (останній токен рядка - тригер), роль вставленої ';' виконує
    EOF (правило eos граматики) - у списку це ';' на позиції кінця файлу."""
    stream = krok_antlr.tokenize(text)
    toks = [(';' if t.type == KrokLexer.SEMI else t.text, t.line, t.column + 1)
            for t in stream.tokens if t.type != -1]
    if stream.tokenSource._mode == KrokLexer.NLSEMI:
        eof = stream.tokens[-1]
        toks.append((';', eof.line, eof.column + 1))
    return toks


def specCol(text, line):
    """Стовпчик вставленої ';' за специфікацією: позиція роздільника рядків (кінця файлу) в рядку line.
    Еталонний лексер після коментаря дає стовпчик початку коментаря (лічильник у коментарі не просувається),
    тому для вставлених ';' порівнюється рядок, а стовпчик перевіряється за специфікацією."""
    return len(text.split('\n')[line - 1].rstrip('\r')) + 1


def analyze(text):
    """('ok', попереджень) або код помилки трансляції."""
    try:
        _, _, sem = krok_antlr.translate(text)
        return 'ok', len(sem.warnings)
    except CompileError as e:
        return e.code, 0


def run(text, stdin=''):
    """Трансляція і виконання: (код CE або None, код завершення, рядки stdout, stderr)."""
    try:
        _, tree, sem = krok_antlr.translate(text)
    except CompileError as e:
        return e.code, 1, [], str(e)
    out = io.StringIO()
    err = krok_antlr.execute(tree, sem, io.StringIO(stdin), out)
    s = out.getvalue()
    lines = s.split('\n')[:-1] if s.endswith('\n') else s.split('\n') if s else []
    return None, (0 if err is None else 2), lines, '' if err is None else str(err)


def tool():
    """Команда java і шлях до antlr-4.13.2-complete.jar (None, якщо їх немає)."""
    java = shutil.which('java')
    jars = [p for p in os.environ.get('CLASSPATH', '').split(';') if p.endswith('.jar')] + \
           [r'C:\Javalib\antlr-4.13.2-complete.jar']
    jar = next((p for p in jars if os.path.exists(p)), None)
    return (java, jar) if java and jar else (None, None)


if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')

    # 1 лексер ANTLR = еталонний лексер специфікації
    for path in EXAMPLES:
        text = open(path, encoding='utf-8').read()
        ours = tokens(text)
        ref = [(t.lexeme, t.line, specCol(text, t.line) if t.implicit else t.col) for t in refLexer.tokenize(text)[0]]
        diff = next(((a, b) for a, b in zip(ours, ref) if a != b), None)
        check(1, 'еталонний лексер: ' + os.path.basename(path), ours == ref,
              '{0} токенів проти {1}, перша розбіжність {2}'.format(len(ours), len(ref), diff))

    # 2 лексичні ситуації та помилки (випадки КП 1)
    src = open(os.path.join(KP, 'KP1', 'tests', 'run_tests.py'), encoding='utf-8').read()
    ns = {}
    exec(compile(src[src.index('cases = ['):src.index('for name, text, expected in cases')], 'kp1', 'exec'), ns)
    exec(compile(src[src.index('errors = ['):src.index('for name, text, state in errors')], 'kp1', 'exec'), ns)
    for name, text, expected in ns['cases']:
        got = [t[0] for t in tokens(text)]
        check(2, 'лексема: ' + name, got == expected, got)
    for name, text, state in ns['errors']:
        try:
            krok_antlr.tokenize(text)
            got = 'немає помилки'
        except CompileError as e:
            got = e.code + ' ' + str(e)
        check(2, 'CE-01: ' + name, got.startswith('CE-01'), got)

    # 3 синтаксичні випадки КП 2
    bad = []
    for group, name, text, expected in kp2.CASES:
        try:
            krok_antlr.parse(krok_antlr.tokenize(text))
            ok = True
        except CompileError:
            ok = False
        if ok != expected or ok != kp2.theirs(text):
            bad.append(name)
    check(3, '{0} випадків синтаксичного аналізу КП 2: те саме рішення, що КП 2 і еталонний розпізнавач'
          .format(len(kp2.CASES)), not bad, bad)

    # 4 семантичні випадки КП 3
    bad = []
    for group, name, text, expected in kp3.CASES:
        got = analyze(text)
        if (got if isinstance(expected, tuple) else got[0]) != expected:
            bad.append('{0}: очікувалось {1}, отримано {2}'.format(name, expected, got))
    check(4, '{0} випадків семантичного аналізу КП 3: ті самі коди CE і попередження'.format(len(kp3.CASES)),
          not bad, '\n'.join(bad))

    # 5 програми КП 5: виведення, RE-NN і код завершення збігаються з результатами CLR
    for group, name, text, stdin, expected in kp5.CASES:
        code, exit_code, out, err = run(text, stdin)
        if isinstance(expected, str):
            good = code == expected
        elif isinstance(expected, tuple):
            good = code is None and exit_code == 2 and out == expected[1] and err == expected[2]
        else:
            good = code is None and exit_code == 0 and out == expected and err == ''
        check(5, '{0}: {1}'.format(group.split()[0], name), good,
              'очікувалось {0}\nотримано    {1}'.format(expected, (code, exit_code, out, err)))

    # 6 вирази: виконання інтерпретатором = обчислення семантичним аналізатором (константні вирази)
    line = ', '.join(kp5.EXPRS)
    const = re.sub(r'\b([abcxy])\b', lambda m: '(' + kp5.VALUES[m.group(1)] + ')', line)
    decl = '\n'.join('{0} := {1}'.format(n, v) for n, v in kp5.VALUES.items())
    r1 = run(kp5.prog(main=decl + '\nfmt.Println(' + line + ')'))
    r2 = run(kp5.prog(main='fmt.Println(' + const + ')'))
    check(6, '{0} виразів: інтерпретатор = згортка константних виразів'.format(len(kp5.EXPRS)),
          r1[0] is None and r1 == r2 and len(r1[2][0].split()) == len(kp5.EXPRS), (r1, r2))

    # 7 подання float: літерали і fmt.Scan
    vals = kp5.floatValues()
    lits = kp5.prog(main='\n'.join('fmt.Println({0})'.format(repr(v) if v >= 0 else '-' + repr(-v)) for v in vals))
    scan = kp5.prog(main='var n int\nvar x float\nfmt.Scan(&n)\nfor i := 0; i < n; i++ {\n\tfmt.Scan(&x)\n'
                         '\tfmt.Println(x)\n}')
    expected = [repr(v) for v in vals]
    a = run(lits)
    b = run(scan, '{0}\n{1}\n'.format(len(vals), ' '.join(repr(v) for v in vals)))
    check(7, '{0} значень float (літерали і fmt.Scan): fmt.Println = найкоротший запис'.format(len(vals)),
          a[2] == expected and b[2] == expected and a[1] == b[1] == 0,
          [x for x in zip(expected, a[2], b[2]) if len(set(x)) > 1][:5])

    # 8 коректні програми КП 3 виконуються: код 0 або помилка часу виконання RE-NN (без збоїв інтерпретатора)
    bad, n = [], 0
    for group, name, text, expected in kp3.CASES:
        if isinstance(expected, tuple):
            n += 1
            try:
                code, exit_code, out, err = run(text, '1 2 3 4 5 6 7 8 9 10\n')
                if code is not None or exit_code == 2 and not err.startswith('runtime error RE-'):
                    bad.append(name)
            except Exception as e:                         # будь-який збій інтерпретатора - помилка тесту
                bad.append('{0}: {1!r}'.format(name, e))
    check(8, '{0} коректних програм КП 3 виконуються інтерпретатором без збоїв'.format(n), not bad, bad)

    # 9 інтерфейс командного рядка
    py = [sys.executable, os.path.join(KP6, 'krok_antlr.py')]
    tmp = tempfile.mkdtemp(prefix='krok_antlr_')
    cases = [('коректна програма: код 0', kp5.prog(main='fmt.Println("ok", 2 ** 10)'), '', 0, 'ok 1024\n', ''),
             ('помилка трансляції: код 1, повідомлення CE', kp5.prog(main='x := 1\nx := 2'), '', 1, '',
              'compile error CE-04 at 9:2: повторне оголошення x в main\n'),
             ('помилка часу виконання: код 2, виведене зберігається', kp5.P['add'], '', 2, 'до ',
              kp5.RE('RE-02', kp5.P['add'], '+ 1', 'integer overflow')[2] + '\n'),
             ('введення з stdin', kp5.P['scanint'], '41', 0, '', '')]
    for name, text, stdin, code, out, err in cases:
        path = os.path.join(tmp, 'p.krok')
        with open(path, 'w', encoding='utf-8') as f:
            f.write(text)
        r = subprocess.run(py + [path], input=stdin.encode('utf-8'), capture_output=True)
        got = (r.returncode, r.stdout.decode('utf-8'), r.stderr.decode('utf-8'))
        check(9, name, got == (code, out, err), got)

    # 10, 11 ціль Java (TestRig) і повторна генерація
    java, jar = tool()
    if java is None:
        check(10, 'Java або antlr-4.13.2-complete.jar не знайдено - тести 10, 11 пропущено', False)
    else:
        jdir = os.path.join(tmp, 'java')
        os.makedirs(jdir)
        for g in ('KrokLexer.g4', 'KrokParser.g4'):
            shutil.copy(os.path.join(KP6, 'grammar', g), jdir)
        env = dict(os.environ, CLASSPATH='.;' + jar)
        subprocess.run([java, 'org.antlr.v4.Tool', 'KrokLexer.g4', 'KrokParser.g4'], cwd=jdir, env=env,
                       capture_output=True)
        javac = os.path.join(os.path.dirname(java), 'javac')
        subprocess.run([javac] + glob.glob(os.path.join(jdir, '*.java')), cwd=jdir, env=env, capture_output=True)
        bad = []
        for path in EXAMPLES + INVALID:
            text = open(path, encoding='utf-8').read()
            r = subprocess.run([java, '-Dstdout.encoding=UTF-8', '-Dstderr.encoding=UTF-8', 'org.antlr.v4.gui.TestRig', 'Krok', 'program', '-encoding', 'UTF-8', path],
                               cwd=jdir, env=env, capture_output=True)
            javaOk = r.returncode == 0 and not r.stdout and not r.stderr
            try:
                krok_antlr.parse(krok_antlr.tokenize(text))
                pyOk = True
            except CompileError:
                pyOk = False
            if javaOk != pyOk or pyOk != (path in EXAMPLES):
                bad.append(os.path.basename(path))
        check(10, 'TestRig (ціль Java) і KrokParser (ціль Python 3): ті самі рішення для {0} програм'
              .format(len(EXAMPLES + INVALID)), not bad, bad)
        path = os.path.join(KP, 'KP1', 'tests', 'base_example.krok')
        r = subprocess.run([java, '-Dstdout.encoding=UTF-8', '-Dstderr.encoding=UTF-8', 'org.antlr.v4.gui.TestRig', 'Krok', 'program', '-tokens', '-encoding', 'UTF-8', path],
                           cwd=jdir, env=env, capture_output=True)
        grun = r.stdout.decode('utf-8').splitlines()
        ours = subprocess.run(py + ['--tokens', '--check', path], capture_output=True).stdout.decode('utf-8')
        ours = [l for l in ours.splitlines() if l.startswith('[@')]
        check(10, 'krok_antlr.py --tokens = grun Krok program -tokens ({0} токенів)'.format(len(grun)),
              grun == ours and len(grun) > 0, next(((a, b) for a, b in zip(grun, ours) if a != b), None))
        gdir = os.path.join(tmp, 'gen')
        r = subprocess.run([java, 'org.antlr.v4.Tool', '-Dlanguage=Python3', '-visitor', '-no-listener', '-o', gdir,
                            'KrokLexer.g4', 'KrokParser.g4'], cwd=os.path.join(KP6, 'grammar'), env=env,
                           capture_output=True)
        names = sorted(os.listdir(gdir)) if os.path.isdir(gdir) else []
        # вміст порівнюється без урахування кінців рядків: git (core.autocrlf) зберігає gen/ з CRLF, ANTLR пише LF
        body = lambda p: open(p, 'rb').read().replace(b'\r\n', b'\n')
        same = names == sorted(f for f in os.listdir(os.path.join(KP6, 'gen')) if not f.startswith('__')) and \
            all(body(os.path.join(gdir, f)) == body(os.path.join(KP6, 'gen', f)) for f in names)
        check(11, 'gen/ = результат antlr4 -Dlanguage=Python3 -visitor ({0} файлів)'.format(len(names)), same, names)
    shutil.rmtree(tmp, ignore_errors=True)

    print('-' * 40)
    print('усі {0} тестів пройдено'.format(total) if not failed else 'не пройдено: {0} із {1}'.format(failed, total))
    sys.exit(1 if failed else 0)
