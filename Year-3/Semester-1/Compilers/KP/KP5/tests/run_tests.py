"""Тестування транслятора krok_cil.py: програма мовою Krok транслюється в il-код, асемблер ilasm (.NET Framework)
створює збірку .exe, яку виконує CLR. Для кожного тесту перевіряється: трансляція успішна, ilasm завершився без
помилок, виведення програми (stdout), повідомлення про помилку (stderr) та код завершення збігаються з очікуваними
(специфікація: помилка часу виконання - повідомлення runtime error RE-NN at рядок:стовпчик: опис і код 2).
Очікуване виведення прикладів програм узято зі специфікації мови Krok (розд. «Приклади програм»).
"""
import contextlib, glob, importlib.util, io, os, random, re, shutil, struct, subprocess, sys, tempfile, textwrap

HERE = os.path.dirname(os.path.abspath(__file__))
KP5 = os.path.dirname(HERE)
KP = os.path.dirname(KP5)
sys.path.insert(0, KP5)
import krok_cil as tr


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


sys.path.insert(0, os.path.join(KP, 'KP3', 'tests'))
kp3 = load('kp3_tests', os.path.join(KP, 'KP3', 'tests', 'run_tests.py'))
ILASM = shutil.which('ilasm') or os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Microsoft.NET', 'Framework64',
                                               'v4.0.30319', 'ilasm.exe')
TMP = tempfile.mkdtemp(prefix='krok_clr_')


def translate(text, name='t'):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        ok = tr.translate(text, name) == ('codeGeneration', True)
    return ok, tr.lastError, out.getvalue()


def execute(name, stdin=''):
    """Асемблювати il-код останньої трансляції та виконати збірку: (код завершення, рядки stdout, stderr)."""
    il = os.path.join(TMP, name + '.il')
    tr.gen.saveILCode(il, tr.ilText)
    r = subprocess.run([ILASM, '/QUIET', il], capture_output=True)
    if r.returncode:
        return 'ilasm', [r.stdout.decode('cp866', 'replace')], ''
    p = subprocess.run([os.path.join(TMP, name + '.exe')], input=stdin.encode('utf-8'), capture_output=True,
                       timeout=120)
    out = p.stdout.decode('utf-8')
    lines = out.split('\n')[:-1] if out.endswith('\n') else out.split('\n') if out else []
    return p.returncode, lines, p.stderr.decode('utf-8')


def prog(decls='', main=''):
    return ('package main\n\nimport "fmt"\n\n' + textwrap.dedent(decls).strip('\n') + '\n\nfunc main() {\n' +
            textwrap.indent(textwrap.dedent(main).strip('\n'), '\t') + '\n}\n')


def example(name):
    return open(os.path.join(KP, 'KP1', 'tests', name + '.krok'), encoding='utf-8').read()


def at(text, needle, offset=0):
    """Позиція рядок:стовпчик першого входження needle у тексті програми (табуляція - один стовпчик)."""
    i = text.index(needle) + offset
    return '{0}:{1}'.format(text.count('\n', 0, i) + 1, i - text.rfind('\n', 0, i))


def RE(code, text, needle, what, out=(), offset=0):
    """Очікуваний результат з помилкою часу виконання: виведення до помилки, повідомлення, код 2."""
    return ('RE', list(out), 'runtime error {0} at {1}: {2}'.format(code, at(text, needle, offset), what))


POINT = 'type Point struct {\n\tx, y float\n}\n'
SWAP = 'func swap(a, b *int) {\n\tt := *a\n\t*a = *b\n\t*b = t\n}\n'
G = ['1 вирази та присвоювання', '2 розгалуження і цикли', '3 функції', '4 масиви та структури',
     '5 введення і виведення', '6 помилки часу виконання', '7 конструкції, яких немає в PSM (КП 4)',
     '8 особливості CLR та il-коду', '9 приклади програм зі специфікації']

P = {   # програми, для яких очікуване повідомлення про помилку залежить від позиції в тексті
    'div0': prog(main='z := 0\nfmt.Println(10 / z)'),
    'fdiv0': prog(main='x := 1.5\nz := 0.0\nfmt.Println(x / z)'),
    'mod0': prog(main='a := 7\nz := 0\nfmt.Println("a", a % z)'),
    'add': prog(main='big := 9223372036854775807\nfmt.Print("до ")\nfmt.Println(big + 1)'),
    'neg': prog(main='m := -9223372036854775807 - 1\nfmt.Println(m)\nfmt.Println(-m)'),
    'mul': prog(main='x := 3037000500\nfmt.Println(x * x)'),
    'inc': prog(main='var a [2]int\na[1] = 9223372036854775807\ni := 1\na[i]++'),
    'mindiv': prog(main='m := -9223372036854775807 - 1\nk := -1\nfmt.Println(m % k)\nfmt.Println(m / k)'),
    'ipow': prog(main='b := 2\nn := 62\nfmt.Println(b ** n)\nn++\nfmt.Println(b ** n)'),
    'fmul': prog(main='x := 1e308\nfmt.Println(x * 10)'),
    'fpow': prog(main='x := -8.0\ny := 0.5\nfmt.Println(x ** y)'),
    'idx': prog('func get(v [3]int, i int) int {\n\treturn v[i]\n}', 'var a [3]int\nfmt.Print("до")\nfmt.Println(get(a, 3))'),
    'idxneg': prog(main='var m [2][3]int\ni := 1\nj := -1\nm[i][j] = 5'),
    'pow': prog(main='n := -2\nfmt.Println(3 ** n)'),
    'rec': prog('func depth(n int) int {\n\treturn depth(n+1) + 1\n}', 'fmt.Println(depth(0))'),
    'scanint': prog(main='var n int\nfmt.Scan(&n)'),
    'scanfloat': prog(main='var x float\nfmt.Scan(&x)'),
    'scanbool': prog(main='var a [2]bool\nfmt.Scan(&a[1])'),
    'scanbig': prog(main='var n int\nfmt.Scan(&n)'),
    'eof': prog(main='var n, k int\nfmt.Scan(&n, &k)\nfmt.Println(n)'),
    'conv': prog(main='x := 1e19\nfmt.Println(int(-x / 10), int(x))'),
}

CASES = [   # (група, опис, текст програми, введення, очікуване: рядки stdout | ('RE', stdout, stderr) | 'CE-NN')
    (G[0], 'цілі: + - * / % (ділення з відкиданням дробової частини)',
     prog(main='a := 7\nb := -3\nfmt.Println(a + b, a - b, a * b, a / b, a % b, -a / 2, -a % 2)'), '',
     ['4 10 -21 -2 1 -3 -1']),
    (G[0], 'дійсні та змішані вирази: неявне int -> float',
     prog(main='x := 2.5\nn := 3\nvar f float = n\nfmt.Println(x + n, n / x, x * 2, n / 2, float(n) / 2, f, int(x * 3))'),
     '', ['5.5 1.2 5.0 1 1.5 3.0 7']),
    (G[0], 'степінь: правоасоціативний, цілий і дійсний',
     prog(main='n := 3\nx := 2.0\nfmt.Println(2 ** n ** 2, x ** n, n ** 0, x ** -1, -n ** 2)'), '',
     ['512 8.0 1 0.5 -9']),
    (G[0], 'порівняння та логічні оператори',
     prog(main='a := 5\nb := 7.5\nok := a < b && !(a == 5) || a != 6\nfmt.Println(a < b, a >= 6, ok, ok == false)'),
     '', ['true false true false']),
    (G[0], 'рядки: конкатенація, len, // у рядку',
     prog(main='s := "Kr" + "ok"\nt := s + "!"\nfmt.Println(t, len("абв"), "a//b", t + "//", len(t))'), '',
     ['Krok! 3 a//b Krok!// 5']),
    (G[0], 'іменовані типи та константи',
     prog('type Celsius float\nconst Zero Celsius = -273.15\nconst N = 4', 'var c Celsius = 36.6\nc = c*9/5 + 32\n'
          'var k [N]int\nfmt.Println(c, Zero, N * 2, len(k))'), '',
     ['{0} -273.15 8 4'.format(repr(36.6 * 9.0 / 5.0 + 32.0))]),
    (G[0], '&& і || за скороченою схемою (індекс поза межами не обчислюється)',
     prog(main='var a [3]int\ni := 5\nif i < 3 && a[i] > 0 {\n\tfmt.Println("in")\n} else {\n\tfmt.Println("out")\n}\n'
               'if i >= 3 || a[i] == 0 {\n\tfmt.Println("ok")\n}'), '', ['out', 'ok']),
    (G[0], 'операнди обчислюються зліва направо (виклик змінює глобальну змінну)',
     prog('var g int\n\nfunc bump() int {\n\tg = g + 10\n\treturn 1\n}', 'g = 1\nx := g + bump()\nfmt.Println(x, g)'),
     '', ['2 11']),
    (G[0], 'інкремент, декремент, нульові значення',
     prog(main='var n int\nvar x float\nvar b bool\nvar s string\nn++\nn++\nx--\nfmt.Println(n, x, b, s + "|")'), '',
     ['2 -1.0 false |']),
    (G[0], 'константи обчислює транслятор; мінімальне значення int',
     prog('const Big = 9223372036854775807\nconst Min = -Big - 1', 'fmt.Println(Min, Big, -(Min + 1), 7 / -2, -7 % 3)'),
     '', ['-9223372036854775808 9223372036854775807 9223372036854775807 -3 -1']),
    (G[1], 'if / else if / else', prog(main='var t int\nfmt.Scan(&t)\nif t < 0 {\n\tfmt.Println("мінус")\n} else if t == 0 '
                                           '{\n\tfmt.Println("нуль")\n} else {\n\tfmt.Println("плюс")\n}'), '0', ['нуль']),
    (G[1], 'for з передумовою і вкладений трикомпонентний',
     prog(main='s := 0\nn := 3\nfor n > 0 {\n\tfor i := 0; i < n; i++ {\n\t\ts = s + i*n\n\t}\n\tn--\n}\nfmt.Println(s, n)'),
     '', ['{0} 0'.format(sum(i * n for n in (3, 2, 1) for i in range(n)))]),
    (G[1], 'крок циклу - виклик функції з параметром-вказівником',
     prog('func inc(p *int) {\n\t*p = *p + 1\n}', 'for i := 0; i < 3; inc(&i) {\n\tfmt.Println(i)\n}'), '',
     ['0', '1', '2']),
    (G[1], 'змінна циклу змінюється в тілі; змінна блоку тіла - новий екземпляр на кожній ітерації',
     prog(main='for k := 10; k > 0; k-- {\n\tk = k - 2\n\tvar c int\n\tc++\n\tfmt.Print(k, c, " ")\n}\nfmt.Println()'),
     '', ['81 51 21 -11 ']),
    (G[2], 'рекурсія та взаємна рекурсія',
     prog('func fact(n int) int {\n\tif n <= 1 {\n\t\treturn 1\n\t}\n\treturn n * fact(n-1)\n}\n' + kp3.EVEN_ODD,
          'fmt.Println(fact(10), isEven(7), isOdd(7))'), '', ['3628800 false true']),
    (G[2], 'масив і структура передаються за значенням',
     prog(POINT + 'func zero(v [3]int, p Point) int {\n\tv[0] = 9\n\tp.x = 9\n\treturn v[0]\n}',
          'var p Point\na := [3]int{1, 2, 3}\nfmt.Println(zero(a, p), a[0], p.x)'), '', ['9 1 0.0']),
    (G[2], 'параметри-вказівники: змінна, елемент масиву, структура',
     prog(POINT + SWAP + 'func move(p *Point, d float) {\n\t*p.x = *p.x + d\n}',
          'a := [3]int{1, 2, 3}\ni := 0\nx := 7\nswap(&a[i], &a[i+2])\nswap(&x, &a[1])\nvar p Point\nmove(&p, 2)\n'
          'fmt.Println(a[0], a[1], a[2], x, p.x)'), '', ['3 7 1 2 2.0']),
    (G[2], 'параметр-вказівник передається далі; та сама змінна двічі (справжнє посилання)',
     prog(SWAP + 'func twice(a, b *int) {\n\tswap(a, b)\n\tswap(a, b)\n\t*a = *a + 1\n}\n'
                 'func both(a, b *int) {\n\t*a = 1\n\t*b = *b + 10\n}',
          'x := 1\ny := 2\ntwice(&x, &y)\nswap(&x, &x)\nboth(&y, &y)\nfmt.Println(x, y)'), '', ['2 11']),
    (G[2], 'вказівник на масив і на структуру з масивом',
     prog('type Box struct {\n\tv [2]int\n}\nfunc fill(a *[3]int, b *Box) {\n\t*a = [3]int{7, 8, 9}\n\t(*b).v[1] = 5\n'
          '\t*b.v[0] = *a[2]\n}', 'var a [3]int\nvar b Box\nfill(&a, &b)\nfmt.Println(a[0], a[2], b.v[0], b.v[1])'), '',
     ['7 9 9 5']),
    (G[2], 'функція повертає структуру та масив',
     prog(POINT + 'func mk(a, b float) Point {\n\tvar p Point\n\tp.x = a\n\tp.y = b\n\treturn p\n}\n'
          'func row(k int) [3]int {\n\treturn [3]int{k, k + 1, k + 2}\n}',
          'q := mk(1, 2)\nr := row(5)\nfmt.Println(q.x + mk(3, 4).y, r[2], row(1)[1], len(row(2)))'), '',
     ['5.0 7 2 3']),
    (G[2], 'глобальні змінні з функцій; виклик як інструкція; результат відкидається',
     prog(POINT + 'var g int\nvar gp Point\nvar total int = 5\n\nfunc set(v int, p Point) int {\n\tg = v\n\tgp = p\n'
          '\ttotal = total + g\n\treturn g\n}', 'var p Point\np.y = 1.5\nset(4, p)\nfmt.Println(g, gp.y, total)'), '',
     ['4 1.5 9']),
    (G[3], 'змінний індекс: читання, запис, ++, двовимірний масив',
     prog(main='var a [4]int\nvar m [2][3]int\nfor i := 0; i < 4; i++ {\n\ta[i] = i * i\n}\nk := 1\na[k+1]++\n'
               'for i := 0; i < 2; i++ {\n\tfor j := 0; j < 3; j++ {\n\t\tm[i][j] = i*3 + j\n\t}\n}\nm[k][k]++\n'
               'fmt.Println(a[k], a[k+1], a[a[1]+2], m[k][2], m[k][k], m[0][k])'), '', ['1 5 9 5 5 1']),
    (G[3], 'присвоєння масиву копіює елементи; рядок масиву як значення',
     prog(main='a := [3]int{1, 2, 3}\nb := a\nb[0] = 9\nvar m [2][3]int\ni := 1\nm[i] = [3]int{7, 8, 9}\nr := m[i]\n'
               'm[0] = r\nr[0] = 0\nfmt.Println(a[0], b[0], r[1], m[0][2], m[1][0], m[0][0])'), '',
     ['1 9 8 9 7 7']),
    (G[3], 'масив структур і структура з масивом (глибока копія)',
     prog('type P struct {\n\tv [2]int\n\tname string\n}', 'var ps [2]P\nps[1].v[0] = 5\ni := 1\nps[i].name = "x"\n'
          'c := ps[i]\nps[0] = c\nc.v[0] = 6\nfmt.Println(ps[i].v[0], ps[0].name, ps[0].v[i-1], c.v[0], ps[0].name + ps[1].name)'),
     '', ['5 x 5 6 xx']),
    (G[3], 'літерал масиву: пропущені елементи нульові; індексування літерала',
     prog(main='a := [4]int{1, 2}\ng := [2][2]float{{1}, {3, 4}}\ni := 1\nvar s [2]string\n'
               'fmt.Println(a[2], a[3], g[0][0], g[0][1], g[1][1], [3]int{4, 5, 6}[i], s[1] + "|")'), '',
     ['0 0 1.0 0.0 4.0 5 |']),
    (G[3], "затінення: змінні з однаковим ім'ям у вкладених блоках",
     prog('var x int = 1', 'fmt.Println(x)\nx := 2.5\n{\n\tx := "s"\n\tfmt.Println(x)\n}\nfor x := 0; x < 1; x++ {\n'
          '\tfmt.Println(x)\n}\nfmt.Println(x)'), '', ['1', 's', '0', '2.5']),
    (G[3], 'глобальні масиви та структури: ініціалізація константами і нульовими значеннями',
     prog(POINT + 'var t = [3]float{1, 2.5}\nvar names [2]string\nvar grid [2][2]int = [2][2]int{{1}, {2, 3}}\nvar o Point',
          'fmt.Println(t[0], t[1], t[2], names[0] + "|", grid[0][0], grid[0][1], grid[1][1], o.x)'), '',
     ['1.0 2.5 0.0 | 1 0 3 0.0']),
    (G[4], 'fmt.Print без роздільників; порожній Println; \\n у рядку',
     prog(main='fmt.Print("a")\nfmt.Print(1, 2)\nfmt.Println("b", true)\nfmt.Println()\nfmt.Print("x\\ny\\n")\n'
               'fmt.Print()\nfmt.Print("кінець")'), '', ['a12b true', '', 'x', 'y', 'кінець']),
    (G[4], 'fmt.Scan: кілька слів в одному рядку; int, float, string, елемент масиву, поле структури',
     prog(POINT, 'var n int\nvar s string\nvar a [2]float\nvar p Point\ni := 1\nfmt.Print("n? ")\n'
          'fmt.Scan(&n, &s, &a[i], &p.y)\nfmt.Println(n + 1, s, a[1], p.y)'), '41 Krok  2.5\n\t3\n',
     ['n? 42 Krok 2.5 3.0']),
    (G[4], 'fmt.Scan: запис int і float зі знаком і ведучими нулями (+007, -.5e1, 2.)',
     prog(main='var n int\nvar x, y float\nfmt.Scan(&n, &x, &y)\nfmt.Println(n, x, y)'), '+007 -.5e1 2.', ['7 -5.0 2.0']),
    (G[4], 'подання значень: float (найкоротший запис), bool, іменований тип',
     prog('type Flag bool', 'x := 0.1\nvar f Flag = true\nfmt.Println(x + 0.2, 1e16, 2.5e-5, x * 50, f, !f, x + 0.7, -0.0)'),
     '', ['{0} 1e+16 2.5e-05 5.0 true false {1} -0.0'.format(repr(0.1 + 0.2), repr(0.1 + 0.7))]),
    (G[4], 'аргументи Println обчислюються до виведення (виклик з fmt.Print усередині)',
     prog('func f() int {\n\tfmt.Print("f ")\n\treturn 2\n}', 'fmt.Println("x =", f())'), '', ['f x = 2']),
    (G[5], 'RE-01: цілочислове ділення на нуль', P['div0'], '', RE('RE-01', P['div0'], '/ z', 'division by zero')),
    (G[5], 'RE-01: дійсне ділення на нуль', P['fdiv0'], '', RE('RE-01', P['fdiv0'], '/ z', 'division by zero')),
    (G[5], 'RE-01: остача від ділення на нуль (аргументи Println не виведено)', P['mod0'], '',
     RE('RE-01', P['mod0'], '% z', 'division by zero')),
    (G[5], 'RE-02: переповнення + (виведене до помилки зберігається)', P['add'], '',
     RE('RE-02', P['add'], '+ 1', 'integer overflow', ['до '])),
    (G[5], 'RE-02: унарний мінус від -9223372036854775808', P['neg'], '',
     RE('RE-02', P['neg'], '-m', 'integer overflow', ['-9223372036854775808'])),
    (G[5], 'RE-02: переповнення *', P['mul'], '', RE('RE-02', P['mul'], '* x', 'integer overflow')),
    (G[5], 'RE-02: переповнення ++ (елемент масиву)', P['inc'], '', RE('RE-02', P['inc'], '++', 'integer overflow')),
    (G[5], 'RE-02: -9223372036854775808 / -1 (а % -1 = 0)', P['mindiv'], '',
     RE('RE-02', P['mindiv'], '/ k', 'integer overflow', ['0'])),
    (G[5], 'RE-02: переповнення цілого степеня', P['ipow'], '',
     RE('RE-02', P['ipow'], '** n)\n}', 'integer overflow', [str(2 ** 62)])),
    (G[5], 'RE-03: дійсне переповнення', P['fmul'], '', RE('RE-03', P['fmul'], '* 10', 'float overflow')),
    (G[5], 'RE-03: (-8.0) ** 0.5 = NaN', P['fpow'], '', RE('RE-03', P['fpow'], '** y', 'float overflow')),
    (G[5], 'RE-04: індекс поза межами (у функції, після fmt.Print)', P['idx'], '',
     RE('RE-04', P['idx'], '[i]', 'index 3 out of range [0, 2]', ['до'])),
    (G[5], "RE-04: від'ємний індекс у лівій частині присвоєння", P['idxneg'], '',
     RE('RE-04', P['idxneg'], '[j]', 'index -1 out of range [0, 2]')),
    (G[5], "RE-05: від'ємний цілий показник степеня", P['pow'], '',
     RE('RE-05', P['pow'], '** n', 'negative exponent -2')),
    (G[5], 'RE-06: нескінченна рекурсія', P['rec'], '', RE('RE-06', P['rec'], 'depth(n+1)', 'stack overflow')),
    (G[5], 'RE-07: слово не є значенням int', P['scanint'], 'abc',
     RE('RE-07', P['scanint'], '&n', 'cannot convert "abc" to int')),
    (G[5], 'RE-07: кома замість крапки у float', P['scanfloat'], '1,5',
     RE('RE-07', P['scanfloat'], '&x', 'cannot convert "1,5" to float')),
    (G[5], 'RE-07: слово не є значенням bool', P['scanbool'], 'True',
     RE('RE-07', P['scanbool'], '&a', 'cannot convert "True" to bool')),
    (G[5], 'RE-07: значення поза множиною int', P['scanbig'], '9223372036854775808',
     RE('RE-07', P['scanbig'], '&n', 'cannot convert "9223372036854775808" to int')),
    (G[5], 'RE-08: потік введення закінчився', P['eof'], '5\n', RE('RE-08', P['eof'], '&k', 'unexpected end of input')),
    (G[5], 'RE-09: int(x) поза множиною int', P['conv'], '', RE('RE-09', P['conv'], 'int(x)', 'value out of int range')),
    (G[6], 'порівняння рядків', prog(main='s := "a"\nt := "Б"\nfmt.Println(s == "b", s != "b", s < t, t >= "А", s + t > "aA")'),
     '', ['false true true true true']),
    (G[6], 'len рядка, прочитаного fmt.Scan (символи Unicode)', prog(main='var s string\nfmt.Scan(&s)\nfmt.Println(len(s))'),
     'абв😀', ['4']),
    (G[6], 'введення значення типу bool', prog(main='var b bool\nfmt.Scan(&b)\nfmt.Println(!b)'), 'false', ['true']),
    (G[6], 'символ нового рядка в рядку-змінній', prog(main='s := "a\\nb"\nfmt.Println(s)'), '', ['a', 'b']),
    (G[6], 'порядок рядків за кодами Unicode (символ поза BMP після U+FF5A)',
     prog(main='a := "😀"\nb := "ｚ"\nfmt.Println(a > b, len(a), len(b + a))'), '', ['true 1 2']),
    (G[7], "імена, що є ключовими словами ilasm (value, add, field, call, string ...)",
     prog('type field struct {\n\tvalue, add int\n}\nvar call int = 2\n\nfunc method(int8 *field) int {\n'
          '\treturn *int8.value + *int8.add + call\n}', 'var value field\nvalue.add = 40\nret := method(&value)\n'
          'fmt.Println(ret)'), '', ['42']),
    (G[7], 'рекурсія глибиною 10 000 (специфікація: не менше 10 000 вкладених викликів)',
     prog('func sum(n int) int {\n\tif n == 0 {\n\t\treturn 0\n\t}\n\treturn n + sum(n-1)\n}',
          'fmt.Println(sum(10000), sum(100000))'), '', ['50005000 5000050000']),
    (G[7], 'порожня структура; структура з рядком (нульове значення "")',
     prog('type E struct {\n}\ntype N struct {\n\tname string\n\te E\n}', 'var n N\nvar e E\nn.e = e\nfmt.Println(n.name + "|")'),
     '', ['|']),
    (G[7], 'іменований тип масиву; масив bool; вказівники *bool, *string, *float; fmt.Scan в іменований тип',
     prog('type Row [3]int\ntype Age int\nfunc flip(b *bool) {\n\t*b = !*b\n}\n'
          'func put(s *string, x *float) {\n\t*s = *s + "!"\n\t*x = 5\n}',
          'var r Row\nr = [3]int{1, 2, 3}\nvar flags [3]bool\nflags[1] = true\nflip(&flags[0])\ns := "hi"\nvar x float\n'
          'put(&s, &x)\nvar a Age\nfmt.Scan(&a)\na++\nfmt.Println(r[2], flags[0], flags[1], flags[2], s, x, a, "ab" < "abc")'),
     '41', ['3 true true false hi! 5.0 42 true']),
    (G[7], 'вираз-виклик з результатом як інструкція (pop); return у циклі',
     prog('func first(v [4]int) int {\n\tfor i := 0; i < 4; i++ {\n\t\tif v[i] > 2 {\n\t\t\treturn i\n\t\t}\n\t}\n\treturn -1\n}',
          'first([4]int{1})\nfmt.Println(first([4]int{1, 5, 3}), first([4]int{}))'), '', ['1 -1']),
    (G[8], 'base_example.krok', example('base_example'), '4 7',
     ['n = 7 m = 4 n! = 5040', '0 1 last', 'Krok:\t"крок" \\ 2026', '43.6 5.0 true true 0.0015 true 512 10']),
    (G[8], '01_types_conversions.krok', example('01_types_conversions'), '', ['3 3.5 3.5 -3 3 Krok 4.0 4']),
    (G[8], '02_if_else.krok (22)', example('02_if_else'), '22', ['комфортно']),
    (G[8], '02_if_else.krok (20)', example('02_if_else'), '20', ['спекотно або рівно 20']),
    (G[8], '02_if_else.krok (-3.5)', example('02_if_else'), '-3.5', ['мороз']),
    (G[8], '03_for_loops.krok', example('03_for_loops'), '2026',
     ['сума цифр: 10', '1\t2\t3\t', '2\t4\t6\t', '3\t6\t9\t', '8 5 2 -1 ']),
    (G[8], '04_recursion.krok', example('04_recursion'), '', ['55 12 0.125 0.125']),
    (G[8], '05_reference_params.krok', example('05_reference_params'), '5 2 9 1 7 3', ['1 2 3 5 7 9']),
    (G[8], '06_arrays_structs.krok', example('06_arrays_structs'), '', ['3 16 5.0 AB copy']),
    (G[8], '07_scope_shadowing.krok', example('07_scope_shadowing'), '', ['1', '3.5', 'local', '0', '1', 'global x = 1']),
    (G[8], '08_runtime_errors.krok (5 1)', example('08_runtime_errors'), '5 1',
     ('RE', [], 'runtime error RE-04 at 14:15: index 5 out of range [0, 2]')),
    (G[8], '08_runtime_errors.krok (1 0)', example('08_runtime_errors'), '1 0',
     ('RE', ['0'], 'runtime error RE-01 at 15:17: division by zero')),
    (G[8], '08_runtime_errors.krok (1 1)', example('08_runtime_errors'), '1 1',
     ('RE', ['0', '10'], 'runtime error RE-02 at 17:18: integer overflow')),
    (G[8], 'nested.krok', example('nested'), '', ['2 4 6 велике парне']),
]
# вирази зі змінними (код виконує CLR) та ті самі вирази з константами (значення обчислює транслятор)
EXPRS = ['a / b', 'a % b', 'b / a', 'b % a', '-a / c', '-a % c', 'a % -c', 'a ** c', 'b ** c', 'c ** c ** c', 'a + b * c',
         '(a + b) * c - a / c', 'x / y', 'x * y - a', 'a / x', 'x ** c', 'y ** c', 'a < b', 'x >= y', 'a == c + 5',
         'a != b && x > y', 'a > b || !(x < y)', 'float(a) / float(c)', 'int(x * y)', 'int(-x)', 'a - -b', 'x + a % c',
         'x / 3.0', 'x ** 0.5', '0.1 * x + y', 'float(b) ** -c', 'int(x * 1e15)']
VALUES = {'a': '7', 'b': '-3', 'c': '2', 'x': '2.5', 'y': '-0.5'}


def differential():
    line = ', '.join(EXPRS)
    const = re.sub(r'\b([abcxy])\b', lambda m: '(' + VALUES[m.group(1)] + ')', line)
    decl = '\n'.join('{0} := {1}'.format(n, v) for n, v in VALUES.items())
    res = []
    for text in (prog(main=decl + '\nfmt.Println(' + line + ')'), prog(main='fmt.Println(' + const + ')')):
        ok, _, _ = translate(text)
        res.append(execute('t')[1] if ok else ['помилка трансляції'])
    return res


def floatValues(n=3000):
    """Значення float для перевірки подання: межі звичайної та експоненційної форм, «важкі» для найкоротшого
    запису числа (0.1 + 0.7), випадкові бітові образи та десяткові дроби."""
    rnd = random.Random(2026)
    vals = [1e-4, 9.999999999999999e-05, 1e-5, 1e15, 1e16, 9999999999999998.0, 1234567890123456.0, 0.1 + 0.7, 0.1 + 0.2,
            5e-324, 2.2250738585072014e-308, 1.7976931348623157e308, 123456789.0, 0.5, 100.0, 1e22, 1e21, 1e100, 3.0]
    while len(vals) < n:
        k = rnd.random()
        if k < 0.4:
            v = struct.unpack('<d', struct.pack('<Q', rnd.getrandbits(64)))[0]
        elif k < 0.7:
            v = float('{0}.{1}'.format(rnd.randint(0, 10 ** rnd.randint(1, 9)), rnd.randint(0, 10 ** rnd.randint(1, 9))))
        else:
            v = rnd.uniform(-1, 1) * 10.0 ** rnd.randint(-30, 30)
        if v == v and abs(v) != float('inf'):
            vals.append(-v if rnd.random() < 0.3 else v)
    return vals


def floatFormat():
    """Значення x записано літералом у програмі (ldc.r8) і прочитано fmt.Scan із запису repr(x); fmt.Println
    виводить x: результат має збігатися з repr(x) Python (найкоротший запис, що однозначно відновлює значення)."""
    vals = floatValues()
    lits = prog(main='\n'.join('fmt.Println({0})'.format(repr(v) if v >= 0 else '-' + repr(-v)) for v in vals))
    scan = prog(main='var n int\nvar x float\nfmt.Scan(&n)\nfor i := 0; i < n; i++ {\n\tfmt.Scan(&x)\n\tfmt.Println(x)\n}')
    good, bad = True, []
    for text, stdin in ((lits, ''), (scan, '{0}\n{1}\n'.format(len(vals), ' '.join(repr(v) for v in vals)))):
        ok, _, _ = translate(text, 'floats')
        code, out, err = execute('floats', stdin) if ok else (None, [], '')
        bad += [(repr(v), o) for v, o in zip(vals, out) if repr(v) != o]
        good = good and ok and code == 0 and len(out) == len(vals)
    return good and not bad, len(vals), bad[:5]


def check(expected, ok, code, result):
    if isinstance(expected, str):
        return not ok and code == expected
    if not ok:
        return False
    exit_code, out, err = result
    if isinstance(expected, tuple):
        return exit_code == 2 and out == expected[1] and err.rstrip('\n') == expected[2]
    return exit_code == 0 and out == expected and err == ''


if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    failed = 0
    for group, name, text, stdin, expected in CASES:
        ok, code, log = translate(text)
        result = execute('t', stdin) if ok else None
        good = check(expected, ok, code, result)
        failed += not good
        print('{0:4} {1}  {2}'.format('ok' if good else 'FAIL', group.split()[0], name))
        if not good:
            got = result if ok else 'помилка трансляції ' + str(code)
            print('       очікувалось {0}\n       отримано    {1}'.format(expected, got))
            print('\n'.join('       | ' + l for l in log.splitlines() if l.startswith(('\t', 'Semantic ERROR'))))
    run, const = differential()
    good = run == const and len(run) == 1 and len(run[0].split()) == len(EXPRS)
    failed += not good
    print('{0:4} 10 {1} виразів: виконання в CLR = обчислення транслятором'.format('ok' if good else 'FAIL', len(EXPRS)))
    if not good:
        print('       CLR:        {0}\n       транслятор: {1}'.format(run, const))
    good, n, bad = floatFormat()
    failed += not good
    print('{0:4} 11 {1} значень float (літерали і fmt.Scan): fmt.Println = repr Python'.format('ok' if good else 'FAIL', n))
    if not good:
        print('       розбіжності: {0}'.format(bad))
    bad = []
    for group, name, text, expected in kp3.CASES:     # семантичні перевірки КП 3 не змінилися
        ok, code, _ = translate(text)
        if isinstance(expected, tuple) and not ok or isinstance(expected, str) and (ok or code != expected):
            bad.append(name)
    failed += bool(bad)
    print('{0:4} 12 {1} тестів семантичного аналізатора КП 3: ті самі коди помилок'
          .format('ok' if not bad else 'FAIL', len(kp3.CASES)) + ('' if not bad else ': ' + '; '.join(bad)))
    # коректні програми КП 3: il-код приймають ilasm і JIT-компілятор CLR (без InvalidProgramException тощо);
    # виконання завершується нормально (0) або помилкою часу виконання RE-NN (2)
    bad, n = [], 0
    for group, name, text, expected in kp3.CASES:
        if isinstance(expected, tuple):
            n += 1
            ok, code, _ = translate(text)
            res = execute('t', '1 2 3 4 5 6 7 8 9 10\n') if ok else ('translate', [], '')
            if res[0] not in (0, 2) or res[0] == 2 and not res[2].startswith('runtime error RE-'):
                bad.append(name)
    failed += bool(bad)
    print('{0:4} 13 {1} коректних програм КП 3 асемблюються ilasm і виконуються CLR без збоїв'
          .format('ok' if not bad else 'FAIL', n) + ('' if not bad else ': ' + '; '.join(bad)))
    shutil.rmtree(TMP, ignore_errors=True)
    print('-' * 40)
    total = len(CASES) + 4
    print('усі {0} тестів пройдено'.format(total) if not failed else 'не пройдено: {0} із {1}'.format(failed, total))
    sys.exit(1 if failed else 0)
