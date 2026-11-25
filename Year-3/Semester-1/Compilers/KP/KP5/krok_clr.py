# Модель модуля CIL та запис .il-файлу для віртуальної стекової машини CLR (КП 5)
# За матеріалами до роботи КП 5 «Трансляція для віртуальної стекової машини CLR»: програма вхідною мовою
# транслюється в il-код, з якого асемблер ilasm створює збірку (.exe), що виконується CLR (.NET).
# Структура il-файлу - за шаблонами методички: clr_module.template (збірка, клас Program, метод Main) та
# clr_function_def.template (функція мови - статичний метод '<Main>ім'я'). Набір інструкцій - як у test1.il:
# ldloca / ldc / ... / stind (присвоювання), ldloc, add, mul, ceq, cgt, brfalse, br, мітки m1:, call.
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
STACK_RESERVE = 0x4000000          # 64 МіБ стека основного потоку: глибина рекурсії понад 10 000 (специфікація)

# Слова, які ilasm 4.8 не приймає як ім'я змінної чи поля (перевірено асемблюванням кожного слова з ilasm.exe);
# такі імена записуються в лапках: 'value'.
ILASM_KEYWORDS = frozenset('''
abstract add algorithm alignment amd64 and ansi any arglist arm arm64 array as assembly assert at auto autochar
beforefieldinit beq bestfit bge bgt ble blob blob_object blt bool box br break brfalse brinst brnull brtrue brzero
bstr bytearray byvalstr call callconv calli callmostderived callvirt carray castclass catch cdecl ceq cf cgt char
charmaperror cil ckfinite class clsid clt codelabel cpblk cpobj currency custom date decimal default demand deny div
dup endfault endfilter endfinally endmac enum error explicit extends extern false famandassem family famorassem
fastcall fault field filetime filter final finally fixed flags float float32 float64 forwarder forwardref
fromunmanaged handler hidebysig hresult ia64 idispatch iidparam il illegal implements import in inheritcheck init
initblk initobj initonly instance int int16 int32 int64 int8 interface internalcall isinst iunknown jmp lasterr ldarg
ldarga ldelem ldelema ldfld ldflda ldftn ldlen ldloc ldloca ldnull ldobj ldsfld ldsflda ldstr ldtoken ldvirtftn leave
legacy library linkcheck literal localloc lpstr lpstruct lptstr lpvoid lpwstr managed marshal mdtoken method
mkrefany modopt modreq mul native neg nested newarr newobj newslot noinlining nomangle nometadata noncasdemand
noncaslinkdemand nooptimization noplatform not notserialized null nullref object objectref off on opt optil or out
permitonly pinned pinvokeimpl pop prefix1 prefix2 prefix3 prefix4 prefix5 prefix6 prefix7 prefixref prejitdeny
prejitgrant preservesig private privatescope property public record refany refanytype refanyval rem reqmin reqopt
reqrefuse reqsecobj request ret retainappdomain retargetable rethrow rtspecialname runtime safearray sealed
sequential serializable shl shr sizeof specialname starg static stdcall stelem stfld stloc stobj storage
stored_object stream streamed_object strict string struct stsfld sub switch synchronized syschar sysstring tbstr
thiscall throw tls to true type typedref uint uint16 uint32 uint64 uint8 unbox unicode unmanaged unmanagedexp
unsigned unused userdefined value valuetype vararg variant vector virtual void wchar winapi windowsruntime with x86
xor'''.split())

MSCORLIB = '[mscorlib]System.'
CULTURE = 'class [mscorlib]System.Globalization.CultureInfo'


def ilName(name):
    """Ім'я в il-коді: просте ідентифікаторне ім'я - як є (ldloc a), інше чи ключове слово ilasm - в лапках."""
    if re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', name) and name not in ILASM_KEYWORDS:
        return name
    return "'" + name + "'"


def ilString(s):
    """Рядковий літерал il-коду: ldstr "..." (escape-послідовності \\t \\n \\r \\" \\\\) або bytearray (UTF-16LE),
    якщо рядок містить інші керувальні символи."""
    if any(ord(ch) < 32 and ch not in '\t\n\r' for ch in s):
        return 'bytearray (' + ' '.join('{0:02X}'.format(b) for b in s.encode('utf-16-le')) + ')'
    esc = {'\\': '\\\\', '"': '\\"', '\n': '\\n', '\t': '\\t', '\r': '\\r'}
    return '"' + ''.join(esc.get(ch, ch) for ch in s) + '"'


# ---------------------------------------------------------------- метод: код, змінні, мітки
class Method:
    """Статичний метод класу Program: функція мови Krok, метод Main або допоміжний метод середовища виконання."""
    def __init__(self, name, ret='void', params=()):
        self.name = name              # ім'я в il-коді ('<Main>fact')
        self.ret = ret                # тип результату CLR
        self.params = list(params)    # [(ім'я в il-коді, тип CLR)]
        self.locals = []              # [(ім'я в il-коді, тип CLR)]
        self.code = []                # [(інструкція, операнд)]; мітка - ('m1:', None)
        self.labels = {}              # таблиця міток { мітка : номер рядка коду }
        self.used = set(n for n, _ in self.params)

    def newLocal(self, name, typ):
        """Локальна змінна методу; однойменні змінні вкладених блоків (затінення) отримують імена x#2, x#3."""
        il, k = name, 1
        while il in self.used:
            k += 1
            il = '{0}#{1}'.format(name, k)
        self.used.add(il)
        self.locals.append((ilName(il), typ))
        return ilName(il)


cur = Method('$draft')              # метод, у який зараз генерується код (прохід 1 - чернетка)
methods = []                          # згенеровані методи функцій мови
helpersUsed = set()                   # використані допоміжні методи середовища виконання
fields = []                           # статичні поля класу Program: [(ім'я, тип CLR)] - глобальні змінні
toView = False                        # друкувати згенеровані інструкції (як configToPrint у КП 4)


def reset():
    global cur
    cur = Method('$draft')
    methods.clear(); helpersUsed.clear(); fields.clear()


def begin(method):
    """Почати генерування коду методу."""
    global cur
    cur = method
    return method


def draft():
    """Код, що генерується поза тілами функцій (прохід 1), відкидається."""
    begin(Method('$draft'))


def emit(op, arg=''):
    """Додати інструкцію CIL до коду поточного методу; повертає її номер."""
    cur.code.append((op, str(arg)))
    if toView and cur.name != '$draft':
        print('    {0:<4} {1:<10} {2}'.format(len(cur.code) - 1, op, arg))
    return len(cur.code) - 1


def pos():
    return len(cur.code)


def cutCode(p):
    """Вилучити код, починаючи з рядка p (константний вираз замінюється його значенням)."""
    removed = cur.code[p:]
    del cur.code[p:]
    return removed


def insertCode(p, instrs):
    """Вставити інструкції перед рядком p. Мітки в il-коді символьні, тому вставка їх не порушує."""
    cur.code[p:p] = [(op, None if arg is None else str(arg)) for op, arg in instrs]


def createLabel():
    """Нова мітка m1, m2, ... (як у test1.il); значення - ще не визначене."""
    lbl = 'm{0}'.format(len(cur.labels) + 1)
    cur.labels[lbl] = 'val_undef'
    return lbl


def setValLabel(lbl):
    """Встановити мітку в поточному місці коду: рядок 'm1:'."""
    cur.labels[lbl] = len(cur.code)
    cur.code.append((lbl + ':', None))


def jf(lbl):          # ПОЛІЗ: m JF  ->  brfalse m
    emit('brfalse', lbl)


def jmp(lbl):         # ПОЛІЗ: m JMP ->  br m
    emit('br', lbl)


def helper(name):
    """Позначити допоміжний метод середовища виконання (та методи, які він викликає) як використаний."""
    if name in helpersUsed:
        return
    helpersUsed.add(name)
    for dep in re.findall(r"Program::'(\$[^']+)'", HELPERS.get(name, ('', ''))[1]):
        helper(dep)


def callHelper(name):
    """Виклик допоміжного методу: call <тип> Program::'$ім'я'(<параметри>)."""
    helper(name)
    sig = HELPERS[name][0]
    emit('call', sig)


def setAt(code, where, what):
    """Запам'ятати позицію операції, що може завершитися помилкою: обробник винятку в Main надрукує її."""
    emit('ldstr', ilString('{0} at {1}: {2}'.format(code, where, what)))
    emit('stsfld', "string Program::'$at'")


# ---------------------------------------------------------------- глибина стека (.maxstack)
def _argCount(sig):
    inner = sig[sig.rindex('(') + 1:sig.rindex(')')].strip()
    return 0 if not inner else inner.count(',') + 1


def stackEffect(op, arg, ret):
    """(вилучається зі стека, додається до стека) для інструкції CIL."""
    if op in ('call', 'callvirt', 'newobj'):
        n = _argCount(arg)
        if op == 'newobj':
            return n, 1
        if op == 'callvirt' or arg.startswith('instance '):
            n += 1
        retType = arg.split()[1] if arg.startswith('instance ') else arg.split()[0]
        return n, 0 if retType == 'void' else 1
    if op == 'ret':
        return (0 if ret == 'void' else 1), 0
    base = op.split('.')[0]
    if op.startswith(('ldc.', 'ldloc', 'ldarg', 'ldsfld', 'ldsflda')) or op in ('ldstr', 'ldnull'):
        return 0, 1
    if op in ('stloc', 'starg', 'stsfld', 'pop', 'brfalse', 'brtrue', 'initobj', 'throw'):
        return 1, 0
    if op == 'dup':
        return 1, 2
    if base in ('add', 'sub', 'mul', 'div', 'rem', 'and', 'or', 'xor', 'ceq', 'cgt', 'clt', 'shl', 'shr') \
            or op.startswith(('ldelem', 'ldelema')):
        return 2, 1
    if base in ('neg', 'not', 'conv', 'ckfinite', 'ldind', 'ldobj', 'ldfld', 'ldflda', 'ldlen', 'newarr',
                'castclass', 'box', 'unbox'):
        return 1, 1
    if base in ('stind', 'stobj', 'stfld'):
        return 2, 0
    if base == 'stelem':
        return 3, 0
    if base in ('beq', 'bne', 'blt', 'bgt', 'ble', 'bge'):
        return 2, 0
    if op in ('br', 'nop', 'leave'):
        return 0, 0
    raise ValueError('невідома інструкція ' + op)


def maxStack(method):
    """Найбільша глибина стека обчислень (для директиви .maxstack): обхід графа переходів від першої інструкції."""
    code = method.code
    where = {op[:-1]: i for i, (op, arg) in enumerate(code) if arg is None}
    depth, work, best = {0: 0}, [0], 0
    while work:
        i = work.pop()
        d = depth[i]
        while i < len(code):
            op, arg = code[i]
            if arg is None:                       # мітка
                i += 1
                if i in depth:
                    break
                depth[i] = d
                continue
            pop_, push = stackEffect(op, arg, method.ret)
            if d < pop_:
                raise ValueError('{0}: стек порожній перед {1} {2} (рядок {3})'.format(method.name, op, arg, i))
            d = d - pop_ + push
            best = max(best, d + pop_ - push, d)
            targets = [arg] if op in ('br', 'brfalse', 'brtrue', 'leave') or op.split('.')[0] in \
                ('beq', 'bne', 'blt', 'bgt', 'ble', 'bge') else []
            for t in targets:
                j = where[t]
                if j not in depth:
                    depth[j] = d if op != 'leave' else 0
                    work.append(j)
            if op in ('br', 'ret', 'throw', 'leave'):
                break
            i += 1
            if i in depth:
                break
            depth[i] = d
    return best


# ---------------------------------------------------------------- допоміжні методи середовища виконання
def _big(text):
    """Скорочення BI / BIM - тип System.Numerics.BigInteger (точна арифметика цілих довільної довжини)."""
    text = text.replace('BIM ', '[System.Numerics]System.Numerics.BigInteger::')
    return re.sub(r'\bBI\b', 'valuetype [System.Numerics]System.Numerics.BigInteger', text)


def _m(sig, body, locals_=''):
    """Допоміжний метод: (сигнатура для call, текст методу)."""
    sig, body, locals_ = _big(sig), _big(body), _big(locals_)
    name = re.search(r"Program::'([^']+)'", sig).group(1)
    ret = sig[:sig.index(" Program::'")]
    params = sig[sig.index('(') + 1:sig.rindex(')')]
    args = ', '.join('{0} {1}'.format(t.strip(), n) for t, n in zip(params.split(','), 'abcdefgh')) if params else ''
    lines = ["  .method assembly hidebysig static {0} '{1}'({2}) cil managed".format(ret, name, args), '  {',
             '    .maxstack 8']
    if locals_:
        lines.append('    .locals init ({0})'.format(locals_))
    for line in body.strip('\n').split('\n'):
        line = line.strip()
        lines.append(line if line.endswith(':') else '    ' + line)
    lines.append("  }} // end of method Program::'{0}'".format(name))
    return sig, '\n'.join(lines)


CONCAT3 = 'call string [mscorlib]System.String::Concat(string, string, string)'
INV = 'call ' + CULTURE + ' [mscorlib]System.Globalization.CultureInfo::get_InvariantCulture()'


def _fail(code, text):
    return '''ldstr "{0} at "
ldarg c
ldstr ": {1}"
{2}
call void Program::'$fail'(string)'''.format(code, text, CONCAT3)


HELPERS = {
    '$fail': _m("void Program::'$fail'(string)", r'''
        call class [mscorlib]System.IO.TextWriter [mscorlib]System.Console::get_Out()
        callvirt instance void [mscorlib]System.IO.TextWriter::Flush()
        call class [mscorlib]System.IO.TextWriter [mscorlib]System.Console::get_Error()
        ldstr "runtime error "
        ldarg a
        call string [mscorlib]System.String::Concat(string, string)
        callvirt instance void [mscorlib]System.IO.TextWriter::WriteLine(string)
        ldc.i4.2
        call void [mscorlib]System.Environment::Exit(int32)
        ret'''),
    # цілочислове ділення: RE-01 (ділення на нуль), RE-02 (-9223372036854775808 / -1)
    '$div': _m("int64 Program::'$div'(int64, int64, string)", '''
        ldarg b
        brtrue NZ
        ''' + _fail('RE-01', 'division by zero') + '''
        NZ:
        ldarg b
        ldc.i8 -1
        bne.un OK
        ldarg a
        ldc.i8 -9223372036854775808
        bne.un OK
        ''' + _fail('RE-02', 'integer overflow') + '''
        OK:
        ldarg a
        ldarg b
        div
        ret'''),
    # остача: знак остачі - як у діленого; a % -1 = 0 (інструкція rem для -9223372036854775808 % -1 дає виняток)
    '$mod': _m("int64 Program::'$mod'(int64, int64, string)", '''
        ldarg b
        brtrue NZ
        ''' + _fail('RE-01', 'division by zero') + '''
        NZ:
        ldarg b
        ldc.i8 -1
        bne.un OK
        ldc.i8 0
        ret
        OK:
        ldarg a
        ldarg b
        rem
        ret'''),
    # дійсне ділення: RE-01 (x / 0.0), RE-03 (результат - нескінченність)
    '$fdiv': _m("float64 Program::'$fdiv'(float64, float64, string)", '''
        ldarg b
        ldc.r8 0.0
        bne.un NZ
        ''' + _fail('RE-01', 'division by zero') + '''
        NZ:
        ldarg a
        ldarg b
        div
        dup
        call bool [mscorlib]System.Double::IsInfinity(float64)
        brfalse OK
        ''' + _fail('RE-03', 'float overflow') + '''
        OK:
        ret'''),
    # цілий степінь (піднесення квадратом): RE-05 (від'ємний показник), RE-02 (переповнення)
    '$ipow': _m("int64 Program::'$ipow'(int64, int64, string)", '''
        ldarg b
        ldc.i8 0
        bge OK
        ldstr "RE-05 at "
        ldarg c
        ldstr ": negative exponent "
        ldarg b
        call string [mscorlib]System.Convert::ToString(int64)
        call string [mscorlib]System.String::Concat(string, string, string, string)
        call void Program::'$fail'(string)
        OK:
        ldc.i8 1
        stloc r
        .try
        {
        LOOP:
        ldarg b
        ldc.i8 0
        ble DONE
        ldarg b
        ldc.i8 1
        and
        brfalse SQUARE
        ldloc r
        ldarg a
        mul.ovf
        stloc r
        SQUARE:
        ldarg b
        ldc.i4.1
        shr
        starg b
        ldarg b
        ldc.i8 0
        ble DONE
        ldarg a
        ldarg a
        mul.ovf
        starg a
        br LOOP
        DONE:
        leave END
        }
        catch [mscorlib]System.OverflowException
        {
        pop
        ''' + _fail('RE-02', 'integer overflow') + '''
        leave END
        }
        END:
        ldloc r
        ret''', 'int64 r'),
    # дійсний степінь за правилами pow: RE-03 (нескінченність або NaN)
    '$fpow': _m("float64 Program::'$fpow'(float64, float64, string)", '''
        ldarg a
        ldarg b
        call float64 [mscorlib]System.Math::Pow(float64, float64)
        dup
        call bool [mscorlib]System.Double::IsInfinity(float64)
        brtrue BAD
        dup
        call bool [mscorlib]System.Double::IsNaN(float64)
        brtrue BAD
        ret
        BAD:
        ''' + _fail('RE-03', 'float overflow') + '''
        ret'''),
    # індекс масиву: RE-04 з повідомленням як у специфікації (index 5 out of range [0, 2])
    '$index': _m("int32 Program::'$index'(int64, int32, string)", '''
        ldarg a
        ldc.i8 0
        blt BAD
        ldarg a
        ldarg b
        conv.i8
        bge BAD
        ldarg a
        conv.i4
        ret
        BAD:
        ldc.i4.7
        newarr [mscorlib]System.String
        dup
        ldc.i4.0
        ldstr "RE-04 at "
        stelem.ref
        dup
        ldc.i4.1
        ldarg c
        stelem.ref
        dup
        ldc.i4.2
        ldstr ": index "
        stelem.ref
        dup
        ldc.i4.3
        ldarg a
        call string [mscorlib]System.Convert::ToString(int64)
        stelem.ref
        dup
        ldc.i4.4
        ldstr " out of range [0, "
        stelem.ref
        dup
        ldc.i4.5
        ldarg b
        ldc.i4.1
        sub
        call string [mscorlib]System.Convert::ToString(int32)
        stelem.ref
        dup
        ldc.i4.6
        ldstr "]"
        stelem.ref
        call string [mscorlib]System.String::Concat(string[])
        call void Program::'$fail'(string)
        ldc.i4.0
        ret'''),
    # подання float за специфікацією: найкоротший запис, що однозначно відновлює значення; якщо
    # 1e-4 <= |x| < 1e16 - звичайна форма з крапкою (5.0, 0.125), інакше експоненційна (1e+16, 2.5e-05)
    '$float': _m("string Program::'$float'(float64)", r'''
        ldarg a
        ldc.r8 0.0
        bne.un NONZERO
        ldc.r8 1.0
        ldarg a
        div
        ldc.r8 0.0
        blt NEGZERO
        ldstr "0.0"
        ret
        NEGZERO:
        ldstr "-0.0"
        ret
        NONZERO:
        ldstr ""
        stloc sign
        ldarg a
        ldc.r8 0.0
        bge POSITIVE
        ldstr "-"
        stloc sign
        POSITIVE:
        ldarg a
        call float64 [mscorlib]System.Math::Abs(float64)
        call int64 [mscorlib]System.BitConverter::DoubleToInt64Bits(float64)
        dup
        ldc.i4.s 52
        shr
        conv.i4
        stloc be
        ldc.i8 0xFFFFFFFFFFFFF
        and
        stloc m
        ldloc be
        ldc.i4.1
        cgt
        ldloc m
        ldc.i8 0
        ceq
        and
        stloc bnd
        ldc.i4 -1074
        stloc e2
        ldloc be
        brfalse EXACT
        ldloc m
        ldc.i8 0x10000000000000
        or
        stloc m
        ldloc be
        ldc.i4 1075
        sub
        stloc e2
        EXACT:
        ldloc m
        call BI BIM op_Implicit(int64)
        ldloc e2
        ldc.i4.0
        blt NEGEXP2
        ldloc e2
        call BI BIM op_LeftShift(BI, int32)
        stloc N
        ldc.i4.0
        stloc q
        br DIGITS
        NEGEXP2:
        ldc.i4.5
        call BI BIM op_Implicit(int32)
        ldc.i4.0
        ldloc e2
        sub
        call BI BIM Pow(BI, int32)
        call BI BIM op_Multiply(BI, BI)
        stloc N
        ldloc e2
        stloc q
        DIGITS:
        ldloca N
        call instance string BIM ToString()
        stloc s
        ldloc s
        callvirt instance int32 [mscorlib]System.String::get_Length()
        ldc.i4.1
        sub
        ldloc q
        add
        stloc k
        ldc.i4.1
        stloc p
        LOOP:
        ldloc k
        stloc e
        ldloc s
        callvirt instance int32 [mscorlib]System.String::get_Length()
        ldloc p
        bgt ROUND
        ldloc N
        stloc D
        br FOUND
        ROUND:
        ldloc s
        ldc.i4.0
        ldloc p
        callvirt instance string [mscorlib]System.String::Substring(int32, int32)
        call BI BIM Parse(string)
        stloc D
        ldloc s
        ldloc p
        callvirt instance char [mscorlib]System.String::get_Chars(int32)
        stloc r
        ldloc r
        ldc.i4.s 53
        blt CHECK
        ldloc r
        ldc.i4.s 53
        bgt UP
        ldloc s
        ldloc p
        ldc.i4.1
        add
        callvirt instance string [mscorlib]System.String::Substring(int32)
        ldc.i4.1
        newarr [mscorlib]System.Char
        dup
        ldc.i4.0
        ldc.i4.s 48
        stelem.i2
        callvirt instance string [mscorlib]System.String::TrimEnd(char[])
        callvirt instance int32 [mscorlib]System.String::get_Length()
        brtrue UP
        ldloca D
        call instance bool BIM get_IsEven()
        brtrue CHECK
        UP:
        ldloc D
        ldc.i4.1
        call BI BIM op_Implicit(int32)
        call BI BIM op_Addition(BI, BI)
        stloc D
        ldloc D
        ldc.i4.s 10
        call BI BIM op_Implicit(int32)
        ldloc p
        call BI BIM Pow(BI, int32)
        call int32 BIM Compare(BI, BI)
        brtrue CHECK
        ldc.i4.s 10
        call BI BIM op_Implicit(int32)
        ldloc p
        ldc.i4.1
        sub
        call BI BIM Pow(BI, int32)
        stloc D
        ldloc k
        ldc.i4.1
        add
        stloc e
        CHECK:
        ldloc e
        ldloc p
        sub
        ldc.i4.1
        add
        stloc t
        ldloc m
        ldloc e2
        ldloc bnd
        ldloc D
        ldloc t
        call int32 Program::'$fits'(int64, int32, bool, BI, int32)
        brfalse FOUND
        ldloc D
        ldc.i4.1
        call BI BIM op_Implicit(int32)
        call BI BIM op_Subtraction(BI, BI)
        stloc D2
        ldloc D2
        ldc.i4.s 10
        call BI BIM op_Implicit(int32)
        ldloc p
        ldc.i4.1
        sub
        call BI BIM Pow(BI, int32)
        call int32 BIM Compare(BI, BI)
        ldc.i4.0
        blt TRYUP
        ldloc m
        ldloc e2
        ldloc bnd
        ldloc D2
        ldloc t
        call int32 Program::'$fits'(int64, int32, bool, BI, int32)
        brtrue TRYUP
        ldloc D2
        stloc D
        br FOUND
        TRYUP:
        ldloc D
        ldc.i4.1
        call BI BIM op_Implicit(int32)
        call BI BIM op_Addition(BI, BI)
        stloc D2
        ldloc D2
        ldc.i4.s 10
        call BI BIM op_Implicit(int32)
        ldloc p
        call BI BIM Pow(BI, int32)
        call int32 BIM Compare(BI, BI)
        ldc.i4.0
        bge NEXTP
        ldloc m
        ldloc e2
        ldloc bnd
        ldloc D2
        ldloc t
        call int32 Program::'$fits'(int64, int32, bool, BI, int32)
        brtrue NEXTP
        ldloc D2
        stloc D
        br FOUND
        NEXTP:
        ldloc p
        ldc.i4.1
        add
        stloc p
        br LOOP
        FOUND:
        ldloca D
        call instance string BIM ToString()
        ldc.i4.1
        newarr [mscorlib]System.Char
        dup
        ldc.i4.0
        ldc.i4.s 48
        stelem.i2
        callvirt instance string [mscorlib]System.String::TrimEnd(char[])
        stloc d
        ldloc d
        callvirt instance int32 [mscorlib]System.String::get_Length()
        stloc n
        ldloc e
        ldc.i4.s -4
        blt EXPFORM
        ldloc e
        ldc.i4.s 16
        bge EXPFORM
        ldloc e
        ldc.i4.0
        blt SMALL
        ldloc n
        ldloc e
        ldc.i4.1
        add
        bgt FRACTION
        ldloc sign
        ldloc d
        ldc.i4.s 48
        ldloc e
        ldc.i4.1
        add
        ldloc n
        sub
        newobj instance void [mscorlib]System.String::.ctor(char, int32)
        ldstr ".0"
        call string [mscorlib]System.String::Concat(string, string, string, string)
        ret
        FRACTION:
        ldloc sign
        ldloc d
        ldc.i4.0
        ldloc e
        ldc.i4.1
        add
        callvirt instance string [mscorlib]System.String::Substring(int32, int32)
        ldstr "."
        ldloc d
        ldloc e
        ldc.i4.1
        add
        callvirt instance string [mscorlib]System.String::Substring(int32)
        call string [mscorlib]System.String::Concat(string, string, string, string)
        ret
        SMALL:
        ldloc sign
        ldstr "0."
        ldc.i4.s 48
        ldc.i4.0
        ldloc e
        sub
        ldc.i4.1
        sub
        newobj instance void [mscorlib]System.String::.ctor(char, int32)
        ldloc d
        call string [mscorlib]System.String::Concat(string, string, string, string)
        ret
        EXPFORM:
        ldloc d
        ldc.i4.0
        ldc.i4.1
        callvirt instance string [mscorlib]System.String::Substring(int32, int32)
        stloc s
        ldloc n
        ldc.i4.1
        ble MANTISSA
        ldloc s
        ldstr "."
        ldloc d
        ldc.i4.1
        callvirt instance string [mscorlib]System.String::Substring(int32)
        call string [mscorlib]System.String::Concat(string, string, string)
        stloc s
        MANTISSA:
        ldloc e
        ldc.i4.0
        blt NEGEXP
        ldstr "e+"
        br EXPONENT
        NEGEXP:
        ldstr "e-"
        ldloc e
        neg
        stloc e
        EXPONENT:
        stloc k_s
        ldloca e
        ldstr "00"
        call instance string [mscorlib]System.Int32::ToString(string)
        stloc d
        ldloc sign
        ldloc s
        ldloc k_s
        ldloc d
        call string [mscorlib]System.String::Concat(string, string, string, string)
        ret''', 'string s, int32 p, string sign, int32 k, int32 e, string d, int32 n, string k_s, int32 be, '
                                      'int64 m, bool bnd, int32 e2, int32 q, int32 r, int32 t, BI N, BI D, BI D2'),
    # x * 2^b * 10^c для невід'ємних b, c (точна арифметика System.Numerics.BigInteger)
    '$scale': _m("BI Program::'$scale'(BI, int32, int32)", """
        ldarg a
        ldarg b
        call BI BIM op_LeftShift(BI, int32)
        ldc.i4.s 10
        call BI BIM op_Implicit(int32)
        ldarg c
        call BI BIM Pow(BI, int32)
        call BI BIM op_Multiply(BI, BI)
        ret"""),
    # чи відновлюється x = a * 2^b з десяткового запису D * 10^e (межі округлення x - половини відстаней до
    # сусідніх значень float; на межі - якщо мантиса a парна: округлення до парного): 0 - так, -1 - запис
    # менший за нижню межу, 1 - більший за верхню
    '$fits': _m("int32 Program::'$fits'(int64, int32, bool, BI, int32)", """
        ldc.i4.2
        ldarg b
        sub
        ldc.i4.0
        call int32 [mscorlib]System.Math::Max(int32, int32)
        stloc A
        ldc.i4.0
        ldarg e
        sub
        ldc.i4.0
        call int32 [mscorlib]System.Math::Max(int32, int32)
        stloc B
        ldarg a
        call BI BIM op_Implicit(int64)
        ldarg b
        ldloc A
        add
        ldloc B
        call BI Program::'$scale'(BI, int32, int32)
        stloc X
        ldarg d
        ldloc A
        ldarg e
        ldloc B
        add
        call BI Program::'$scale'(BI, int32, int32)
        stloc C
        ldc.i4.1
        call BI BIM op_Implicit(int32)
        ldarg b
        ldc.i4.1
        sub
        ldloc A
        add
        ldloc B
        call BI Program::'$scale'(BI, int32, int32)
        dup
        stloc H
        stloc L
        ldarg c
        brfalse SYMMETRIC
        ldc.i4.1
        call BI BIM op_Implicit(int32)
        ldarg b
        ldc.i4.2
        sub
        ldloc A
        add
        ldloc B
        call BI Program::'$scale'(BI, int32, int32)
        stloc L
        SYMMETRIC:
        ldloc C
        ldloc X
        ldloc H
        call BI BIM op_Addition(BI, BI)
        call int32 BIM Compare(BI, BI)
        stloc ch
        ldloc C
        ldloc X
        ldloc L
        call BI BIM op_Subtraction(BI, BI)
        call int32 BIM Compare(BI, BI)
        stloc cl
        ldloc ch
        ldc.i4.0
        bgt ABOVE
        ldloc cl
        ldc.i4.0
        blt BELOW
        ldloc ch
        ldc.i4.0
        beq TIEHI
        ldloc cl
        ldc.i4.0
        beq TIELO
        ldc.i4.0
        ret
        TIEHI:
        ldarg a
        ldc.i8 1
        and
        conv.i4
        ret
        TIELO:
        ldarg a
        ldc.i8 1
        and
        conv.i4
        neg
        ret
        ABOVE:
        ldc.i4.1
        ret
        BELOW:
        ldc.i4.m1
        ret""", 'int32 A, int32 B, BI X, BI C, BI H, BI L, int32 ch, int32 cl'),
    # розташування десяткового запису D * 10^c відносно меж округлення невід'ємного float a (як $fits)
    '$near': _m("int32 Program::'$near'(float64, BI, int32)", """
        ldarg a
        call int64 [mscorlib]System.BitConverter::DoubleToInt64Bits(float64)
        dup
        ldc.i4.s 52
        shr
        conv.i4
        stloc be
        ldc.i8 0xFFFFFFFFFFFFF
        and
        stloc m
        ldloc be
        ldc.i4.1
        cgt
        ldloc m
        ldc.i8 0
        ceq
        and
        stloc bnd
        ldc.i4 -1074
        stloc e2
        ldloc be
        brfalse CALL
        ldloc m
        ldc.i8 0x10000000000000
        or
        stloc m
        ldloc be
        ldc.i4 1075
        sub
        stloc e2
        CALL:
        ldloc m
        ldloc e2
        ldloc bnd
        ldarg b
        ldarg c
        call int32 Program::'$fits'(int64, int32, bool, BI, int32)
        ret""", 'int32 be, int64 m, bool bnd, int32 e2'),
    '$bool': _m("string Program::'$bool'(bool)", '''
        ldarg a
        brtrue T
        ldstr "false"
        ret
        T:
        ldstr "true"
        ret'''),
    # len(s): кількість символів Unicode (а не кодових одиниць UTF-16)
    '$len': _m("int64 Program::'$len'(string)", '''
        call class [mscorlib]System.Text.Encoding [mscorlib]System.Text.Encoding::get_UTF32()
        ldarg a
        callvirt instance int32 [mscorlib]System.Text.Encoding::GetByteCount(string)
        ldc.i4.4
        div
        conv.i8
        ret'''),
    # порівняння рядків лексикографічно за кодами символів Unicode: у UTF-16 сурогатні пари (символи понад
    # U+FFFF) мають іти після U+E000..U+FFFF, тому код одиниці виправляється: c >= 0xE000 ? c - 0x800 : c + 0x2000
    '$scmp': _m("int32 Program::'$scmp'(string, string)", '''
        ldarg a
        callvirt instance int32 [mscorlib]System.String::get_Length()
        ldarg b
        callvirt instance int32 [mscorlib]System.String::get_Length()
        call int32 [mscorlib]System.Math::Min(int32, int32)
        stloc n
        ldc.i4.0
        stloc i
        LOOP:
        ldloc i
        ldloc n
        bge END
        ldarg a
        ldloc i
        callvirt instance char [mscorlib]System.String::get_Chars(int32)
        stloc x
        ldarg b
        ldloc i
        callvirt instance char [mscorlib]System.String::get_Chars(int32)
        stloc y
        ldloc x
        ldloc y
        bne.un DIFF
        ldloc i
        ldc.i4.1
        add
        stloc i
        br LOOP
        DIFF:
        ldloc x
        call int32 Program::'$cp'(int32)
        ldloc y
        call int32 Program::'$cp'(int32)
        sub
        ret
        END:
        ldarg a
        callvirt instance int32 [mscorlib]System.String::get_Length()
        ldarg b
        callvirt instance int32 [mscorlib]System.String::get_Length()
        sub
        ret''', 'int32 n, int32 i, int32 x, int32 y'),
    '$cp': _m("int32 Program::'$cp'(int32)", '''
        ldarg a
        ldc.i4 0xD800
        blt KEEP
        ldarg a
        ldc.i4 0xE000
        blt SURROGATE
        ldarg a
        ldc.i4 0x800
        sub
        ret
        SURROGATE:
        ldarg a
        ldc.i4 0x2000
        add
        ret
        KEEP:
        ldarg a
        ret'''),
    # fmt.Scan: наступне слово (найдовша послідовність непробільних символів) або null у кінці потоку;
    # перед введенням буфер виведення записується в потік
    '$word': _m("string Program::'$word'()", '''
        call class [mscorlib]System.IO.TextWriter [mscorlib]System.Console::get_Out()
        callvirt instance void [mscorlib]System.IO.TextWriter::Flush()
        SKIP:
        call int32 [mscorlib]System.Console::Read()
        stloc c
        ldloc c
        ldc.i4.m1
        beq EOF
        ldloc c
        call bool Program::'$space'(int32)
        brtrue SKIP
        newobj instance void [mscorlib]System.Text.StringBuilder::.ctor()
        stloc sb
        WORD:
        ldloc sb
        ldloc c
        conv.u2
        callvirt instance class [mscorlib]System.Text.StringBuilder [mscorlib]System.Text.StringBuilder::Append(char)
        pop
        call int32 [mscorlib]System.Console::Read()
        stloc c
        ldloc c
        ldc.i4.m1
        beq DONE
        ldloc c
        call bool Program::'$space'(int32)
        brfalse WORD
        DONE:
        ldloc sb
        callvirt instance string [mscorlib]System.Object::ToString()
        ret
        EOF:
        ldnull
        ret''', 'int32 c, class [mscorlib]System.Text.StringBuilder sb'),
    '$space': _m("bool Program::'$space'(int32)", '''
        ldarg a
        ldc.i4.s 32
        beq YES
        ldarg a
        ldc.i4.s 9
        beq YES
        ldarg a
        ldc.i4.s 10
        beq YES
        ldarg a
        ldc.i4.s 13
        ceq
        ret
        YES:
        ldc.i4.1
        ret'''),
    # слово або RE-08 (потік введення закінчився)
    '$input': _m("string Program::'$input'(string)", '''
        call string Program::'$word'()
        dup
        brtrue OK
        pop
        ldstr "RE-08 at "
        ldarg a
        ldstr ": unexpected end of input"
        ''' + CONCAT3 + '''
        call void Program::'$fail'(string)
        ldnull
        OK:
        ret'''),
    '$badInput': _m("void Program::'$badInput'(string, string, string)", '''
        ldc.i4.6
        newarr [mscorlib]System.String
        dup
        ldc.i4.0
        ldstr "RE-07 at "
        stelem.ref
        dup
        ldc.i4.1
        ldarg c
        stelem.ref
        dup
        ldc.i4.2
        ldstr ": cannot convert \\""
        stelem.ref
        dup
        ldc.i4.3
        ldarg a
        stelem.ref
        dup
        ldc.i4.4
        ldstr "\\" to "
        stelem.ref
        dup
        ldc.i4.5
        ldarg b
        stelem.ref
        call string [mscorlib]System.String::Concat(string[])
        call void Program::'$fail'(string)
        ret'''),
    # int: необов'язковий знак і десяткові цифри (NumberStyles.AllowLeadingSign = 4); поза межами int - RE-07
    '$scanInt': _m("int64 Program::'$scanInt'(string)", '''
        ldarg a
        call string Program::'$input'(string)
        stloc w
        ldloc w
        ldc.i4.4
        ''' + INV + '''
        ldloca v
        call bool [mscorlib]System.Int64::TryParse(string, valuetype [mscorlib]System.Globalization.NumberStyles, class [mscorlib]System.IFormatProvider, int64&)
        brtrue OK
        ldloc w
        ldstr "int"
        ldarg a
        call void Program::'$badInput'(string, string, string)
        OK:
        ldloc v
        ret''', 'string w, int64 v'),
    # float: необов'язковий знак і запис за формою IntLit / FloatLit (2.  .5  1e3  007.5); нескінченність - RE-07.
    # Double.TryParse (.NET Framework) дає наближення, яке уточнюється до найближчого значення float точною
    # арифметикою BigInteger (сусіднє значення - бітовий образ +-1, доки запис не потрапить у межі округлення)
    '$scanFloat': _m("float64 Program::'$scanFloat'(string)", r"""
        ldarg a
        call string Program::'$input'(string)
        stloc w
        ldloc w
        ldstr "^[+-]?([0-9]+[.]?[0-9]*|[.][0-9]+)([eE][+-]?[0-9]+)?$"
        call bool [System]System.Text.RegularExpressions.Regex::IsMatch(string, string)
        brfalse BAD
        ldloc w
        ldc.i4 167
        """ + INV + """
        ldloca v
        call bool [mscorlib]System.Double::TryParse(string, valuetype [mscorlib]System.Globalization.NumberStyles, class [mscorlib]System.IFormatProvider, float64&)
        brfalse BAD
        ldloc v
        call bool [mscorlib]System.Double::IsInfinity(float64)
        brtrue BAD
        ldloc w
        callvirt instance string [mscorlib]System.String::ToLowerInvariant()
        stloc s
        ldloc s
        ldc.i4.0
        callvirt instance char [mscorlib]System.String::get_Chars(int32)
        stloc k
        ldloc k
        ldc.i4.s 43
        beq STRIP
        ldloc k
        ldc.i4.s 45
        bne.un UNSIGNED
        STRIP:
        ldloc s
        ldc.i4.1
        callvirt instance string [mscorlib]System.String::Substring(int32)
        stloc s
        UNSIGNED:
        ldc.i4.0
        stloc ex
        ldloc s
        stloc mant
        ldloc s
        ldc.i4.s 101
        callvirt instance int32 [mscorlib]System.String::IndexOf(char)
        stloc k
        ldloc k
        ldc.i4.0
        blt MANT
        ldloc s
        ldloc k
        ldc.i4.1
        add
        callvirt instance string [mscorlib]System.String::Substring(int32)
        dup
        callvirt instance int32 [mscorlib]System.String::get_Length()
        ldc.i4.6
        ble EXPOK
        pop
        br DONE
        EXPOK:
        """ + INV + """
        call int32 [mscorlib]System.Int32::Parse(string, class [mscorlib]System.IFormatProvider)
        stloc ex
        ldloc s
        ldc.i4.0
        ldloc k
        callvirt instance string [mscorlib]System.String::Substring(int32, int32)
        stloc mant
        MANT:
        ldloc ex
        stloc t
        ldloc mant
        stloc digits
        ldloc mant
        ldc.i4.s 46
        callvirt instance int32 [mscorlib]System.String::IndexOf(char)
        stloc k
        ldloc k
        ldc.i4.0
        blt TRIM
        ldloc ex
        ldloc mant
        callvirt instance int32 [mscorlib]System.String::get_Length()
        sub
        ldloc k
        add
        ldc.i4.1
        add
        stloc t
        ldloc mant
        ldloc k
        ldc.i4.1
        callvirt instance string [mscorlib]System.String::Remove(int32, int32)
        stloc digits
        TRIM:
        ldloc digits
        ldc.i4.1
        newarr [mscorlib]System.Char
        dup
        ldc.i4.0
        ldc.i4.s 48
        stelem.i2
        callvirt instance string [mscorlib]System.String::TrimStart(char[])
        stloc digits
        ldloc digits
        callvirt instance int32 [mscorlib]System.String::get_Length()
        dup
        brfalse DONEPOP
        ldloc t
        add
        dup
        ldc.i4 310
        bgt DONEPOP
        ldc.i4 -400
        blt DONE
        ldloc digits
        call BI BIM Parse(string)
        stloc D
        ldloc v
        ldc.r8 0.0
        clt
        stloc minus
        ldloc v
        call float64 [mscorlib]System.Math::Abs(float64)
        stloc v
        ldc.i4.0
        stloc i
        LOOP:
        ldloc v
        ldloc D
        ldloc t
        call int32 Program::'$near'(float64, BI, int32)
        dup
        brfalse FOUNDPOP
        conv.i8
        ldloc v
        call int64 [mscorlib]System.BitConverter::DoubleToInt64Bits(float64)
        add
        call float64 [mscorlib]System.BitConverter::Int64BitsToDouble(int64)
        stloc v
        ldloc i
        ldc.i4.1
        add
        dup
        stloc i
        ldc.i4.8
        blt LOOP
        br SIGN
        FOUNDPOP:
        pop
        SIGN:
        ldloc v
        call bool [mscorlib]System.Double::IsInfinity(float64)
        brtrue BAD
        ldloc minus
        brfalse DONE
        ldloc v
        neg
        stloc v
        br DONE
        DONEPOP:
        pop
        DONE:
        ldloc v
        ret
        BAD:
        ldloc w
        ldstr "float"
        ldarg a
        call void Program::'$badInput'(string, string, string)
        ldc.r8 0.0
        ret""", 'string w, float64 v, string s, int32 k, int32 ex, string mant, string digits, int32 t, BI D, '
              'bool minus, int32 i'),
    '$scanBool': _m("bool Program::'$scanBool'(string)", '''
        ldarg a
        call string Program::'$input'(string)
        stloc w
        ldloc w
        ldstr "true"
        call bool [mscorlib]System.String::op_Equality(string, string)
        brfalse NOTTRUE
        ldc.i4.1
        ret
        NOTTRUE:
        ldloc w
        ldstr "false"
        call bool [mscorlib]System.String::op_Equality(string, string)
        brfalse BAD
        ldc.i4.0
        ret
        BAD:
        ldloc w
        ldstr "bool"
        ldarg a
        call void Program::'$badInput'(string, string, string)
        ldc.i4.0
        ret''', 'string w'),
    '$scanString': _m("string Program::'$scanString'(string)", '''
        ldarg a
        call string Program::'$input'(string)
        ret'''),
}


# ---------------------------------------------------------------- запис il-файлу за шаблонами методички
def template(name):
    """Шаблон з матеріалів до роботи КП 5 (файл поруч із транслятором)."""
    path = os.path.join(HERE, name)
    if not os.path.exists(path):
        raise SystemExit('Translator: немає файлу шаблону {0} - скопіюйте його з матеріалів до роботи КП 5 у теку {1}'
                         .format(name, HERE))
    with open(path, encoding='utf-8') as f:
        return f.read()


def codeLines(code, indent='    '):
    """Рядки коду: інструкція з операндом (як у test1.il), мітки - з початку рядка, вміст блоків .try / catch -
    з додатковим відступом."""
    out, depth = [], 0
    for op, arg in code:
        pad = indent + '  ' * depth
        if arg is None:
            out.append(op)
        elif op == '}':
            depth -= 1
            out.append(indent + '  ' * depth + op)
        elif op.startswith('.') or op == '{' or op.startswith('catch'):
            out.append(pad + op + (' ' + arg if arg else ''))
            depth += op == '{'
        else:
            out.append(pad + ('{0:<10} {1}'.format(op, arg) if arg else op))
    return '\n'.join(out)


def localsText(locals_):
    if not locals_:
        return ''
    return '\n' + ',\n'.join('       [{0}]  {1} {2}'.format(i, t, n) for i, (n, t) in enumerate(locals_)) + '\n     '


def functionText(m):
    """Метод функції мови за шаблоном clr_function_def.template (тип результату - тип функції)."""
    t = template('clr_function_def.template')
    t = t.replace('static int32', 'static ' + m.ret, 1)
    t = t.replace('<function_name>', m.name[len('<Main>'):])
    t = t.replace('<type_args_list>', ', '.join('{0} {1}'.format(typ, n) for n, typ in m.params))
    t = t.replace('//.maxstack  8', '.maxstack  {0}'.format(max(maxStack(m), 1)))
    t = t.replace('<vars_items>', localsText(m.locals))
    return t.replace('<code_items>', codeLines(m.code).lstrip())


def moduleText(name, mainCode, mainStack, structs):
    """Текст il-файлу за шаблоном clr_module.template."""
    # збірки, на які посилаються використані допоміжні методи: Regex (System.dll), BigInteger (System.Numerics.dll)
    externs = [a for a in ('System', 'System.Numerics') if any('[' + a + ']' in HELPERS[h][1] for h in helpersUsed)]
    t = template('clr_module.template')
    asm = ilName(name)
    t = t.replace('<assembly_name>', asm)
    t = t.replace('<module_name>.exe', ilName(name + '.exe') if asm != name else name + '.exe')
    lines = t.split('\n')
    i = next(k for k, l in enumerate(lines) if l.startswith('.module'))
    lines.insert(i + 1, '.stackreserve 0x{0:08x}       // стек основного потоку: глибока рекурсія, RE-06'
                 .format(STACK_RESERVE))
    for asm_ in externs:                  # Regex (System.dll) для fmt.Scan у float, BigInteger (System.Numerics.dll)
        j = next(k for k, l in enumerate(lines) if l.startswith('// Our assembly'))
        lines[j:j] = ['.assembly extern ' + asm_, '{', '  .publickeytoken = (B7 7A 5C 56 19 34 E0 89 )',
                      '  .ver 4:0:0:0', '}', '']
    t = '\n'.join(lines)
    t = t.replace('// .maxstack  8', '.maxstack  {0}'.format(mainStack))
    t = t.replace('<vars_items>', '')
    t = t.replace('<code_items>', codeLines(mainCode).lstrip())
    defs = list(structs)
    defs.append('  .field static string \'$at\'          // позиція операції, що може завершитися помилкою')
    defs += ['  .field static {0} {1}'.format(t_, n) for n, t_ in fields]
    defs += [functionText(m) for m in methods]
    defs += [HELPERS[h][1] for h in sorted(helpersUsed)]
    return t.replace('<function_def>', '\n\n'.join(defs).lstrip())


def saveILCode(path, text):
    """Записати il-файл (UTF-8 з BOM: ilasm читає рядки ldstr з кирилицею)."""
    with open(path, 'w', encoding='utf-8-sig', newline='\r\n') as f:
        f.write(text)
