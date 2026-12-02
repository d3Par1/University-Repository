# Семантичний аналізатор мови Krok на дереві розбору, побудованому аналізатором, який згенерував ANTLR4.
# Клас Semantic успадковує згенерований KrokParserVisitor (шаблон Visitor, лекція 14: Parser -> AST -> Tree Visitor).
# Правила семантики - ті самі, що в КП 3 (krok_sem.py): таблиця імен з контекстами (forTabNames.py), типи виразів
# та інструкцій, обчислення константних виразів, коди помилок CE-03...CE-17 за специфікацією мови Krok.
# Крім перевірки, аналізатор позначає вузли дерева: ctx.ty - тип виразу (з константним значенням ty.val), для
# інструкцій - форма та типи, потрібні інтерпретатору (krok_interp.py) для неявного розширення int -> float.
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gen'))
from antlr4 import Token
from KrokParser import KrokParser
from KrokParserVisitor import KrokParserVisitor

TYPES = ('int', 'float', 'bool', 'string')
NUMERIC = ('int', 'float')
REL_OPS = ('==', '!=', '<', '<=', '>', '>=')
SPECIAL = ('void', 'type_error', 'undeclared_variable', 'func', 'type', 'struct', 'pending', 'resolving')
INT_MIN, INT_MAX = -2 ** 63, 2 ** 63 - 1

semCodes = {          # вид семантичної помилки : код помилки трансляції за специфікацією мови
    'undeclared_variable': 'CE-03', 'redeclared': 'CE-04', 'type_error': 'CE-05', 'conversion_error': 'CE-06',
    'not_lvalue': 'CE-07', 'call_error': 'CE-08', 'return_error': 'CE-09', 'const_error': 'CE-10',
    'array_error': 'CE-11', 'field_error': 'CE-12', 'program_error': 'CE-13', 'import_error': 'CE-14',
    'void_value': 'CE-15', 'global_init': 'CE-16', 'simple_stmt': 'CE-17'}


class CompileError(Exception):
    """Помилка трансляції CE-NN з позицією рядок:стовпчик (стовпчики з 1, табуляція - один стовпчик)."""
    def __init__(self, code, line, col, message):
        super().__init__(message)
        self.code, self.line, self.col, self.message = code, line, col, message

    def __str__(self):
        return 'compile error {0} at {1}:{2}: {3}'.format(self.code, self.line, self.col, self.message)


class Ty(str):
    """Тип виразу або інструкції - рядок ('int', '[3]float', 'Point', '*int', 'void') з атрибутами (як у КП 3):
    val - значення константного виразу (None - не константа); lit - літерал (можливо, з унарним + чи -);
    lvalue - (контекст, ім'я) змінної, якій належить адресований вираз (None - не l-значення);
    call - результат виклику функції; addr - вираз &x; kind, name - клас та ім'я ідентифікатора-операнда;
    term - інструкція завершальна (закінчується return); empty - порожній список інструкцій."""
    def __new__(cls, typeName, **attrs):
        obj = str.__new__(cls, typeName)
        obj.val = attrs.get('val')
        obj.lit = attrs.get('lit', False)
        obj.lvalue = attrs.get('lvalue')
        obj.call = attrs.get('call', False)
        obj.addr = attrs.get('addr', False)
        obj.kind = attrs.get('kind')
        obj.name = attrs.get('name')
        obj.term = attrs.get('term', False)
        obj.empty = attrs.get('empty', False)
        return obj


def pos(x):
    """Позиція (рядок, стовпчик) токена або вузла дерева розбору; стовпчики нумеруються з 1."""
    tok = x.symbol if hasattr(x, 'symbol') else x if isinstance(x, Token) else x.start
    return tok.line, tok.column + 1


def srcText(ctx):
    """Текст програми, з якого побудовано вузол ctx (для повідомлень про помилки)."""
    return ctx.start.getInputStream().getText(ctx.start.start, ctx.stop.stop)


def strValue(lexeme):
    """Значення рядкового літерала (escape-послідовності \\n \\t \\r \\" \\\\)."""
    esc = {'n': '\n', 't': '\t', 'r': '\r', '"': '"', '\\': '\\'}
    body, res, i = lexeme[1:-1], [], 0
    while i < len(body):
        if body[i] == '\\':
            res.append(esc[body[i + 1]])
            i += 2
        else:
            res.append(body[i])
            i += 1
    return ''.join(res)


def idiv(a, b):
    """Цілочислове ділення з округленням частки в бік нуля."""
    q = abs(a) // abs(b)
    return q if (a >= 0) == (b >= 0) else -q


def simpleIdent(expr):
    """Токен IDENT, якщо вираз - лише ідентифікатор (без дужок, операторів і суфіксів), інакше None."""
    node = expr
    while isinstance(node, (KrokParser.ExpressionContext, KrokParser.OrExprContext, KrokParser.AndExprContext,
                            KrokParser.RelExprContext, KrokParser.AddExprContext, KrokParser.MulExprContext,
                            KrokParser.UnaryExprContext, KrokParser.PowerExprContext, KrokParser.PrimaryExprContext)):
        if node.getChildCount() != 1:
            return None
        node = node.getChild(0)
    if isinstance(node, KrokParser.OperandContext) and node.IDENT() is not None:
        return node.IDENT()
    return None


def containsCall(ctx):
    """Чи містить піддерево виклик функції (не приведення типу) - такий вираз не є константним."""
    if isinstance(ctx, KrokParser.ArgumentsContext) and getattr(ctx, 'isCall', False):
        return True
    return any(containsCall(c) for c in (ctx.children or []) if hasattr(c, 'children'))


class Semantic(KrokParserVisitor):
    """Семантичний аналіз програми (два проходи, як у КП 3): прохід 1 - оголошення блока пакета (типи, константи,
    змінні, сигнатури функцій; оголошення, що стоїть нижче, опрацьовується на вимогу), прохід 2 - тіла функцій."""

    def __init__(self):
        # tabName = { контекст : {'declIn', 'level', 'blocks', 'names': { ім'я : (номер, клас, тип, значення, параметри) }} }
        self.tabName = {'univ': {'declIn': '-', 'level': 0, 'blocks': 0, 'names': {}}}
        self.topDecl = {}         # { ім'я блока пакета : номер оголошення верхнього рівня }
        self.decls = []           # оголошення верхнього рівня (TopLevelDeclContext) у порядку запису
        self.done = set()         # номери вже опрацьованих оголошень (проход 1)
        self.funcs = {}           # { ім'я функції : FuncDeclContext }
        self.cxt = 'univ'
        self.passNo = 1
        self.curDecl = 0
        self.currentFunc = None   # (ім'я, тип результату) функції, тіло якої аналізується
        self.fmtImported = False
        self.warnings = []

    # ------------------------------------------------------------ повідомлення
    def fail(self, kind, where, message):
        line, col = pos(where)
        raise CompileError(semCodes[kind], line, col, message)

    def warn(self, where, message):
        line, col = pos(where)
        if (line, message) not in [(w[0], w[2]) for w in self.warnings]:
            self.warnings.append((line, col, message))

    # ------------------------------------------------------------ таблиця імен
    def openContext(self, name=None):
        if name is None:
            self.tabName[self.cxt]['blocks'] += 1
            name = '{0}.{1}'.format(self.cxt, self.tabName[self.cxt]['blocks'])
        self.tabName[name] = {'declIn': self.cxt, 'level': self.tabName[self.cxt]['level'] + 1, 'blocks': 0,
                              'names': {}}
        self.cxt = name
        return name

    def closeContext(self):
        self.cxt = self.tabName[self.cxt]['declIn']

    def insertName(self, c, name, where, kind, typ, val, extra='-'):
        names = self.tabName[c]['names']
        if name in names:
            self.fail('redeclared', where, 'повторне оголошення {0} в {1}'.format(name, c))
        names[name] = (len(names), kind, str(typ), val, extra)

    def findName(self, name, c, contexts=None):
        contexts = [] if contexts is None else contexts
        contexts.append(c)
        attr = self.tabName[c]['names'].get(name)
        if attr is not None:
            return c, attr, contexts
        if c == 'univ':
            return None, None, contexts
        return self.findName(name, self.tabName[c]['declIn'], contexts)

    def isInitVar(self, name, c):
        return self.tabName[c]['names'][name][3] == 'assigned'

    def setAssigned(self, lvalue):
        if lvalue is not None:
            c, name = lvalue
            idx, kind, typ, val, extra = self.tabName[c]['names'][name]
            if val == 'undefined':
                self.tabName[c]['names'][name] = (idx, kind, typ, 'assigned', extra)

    def registerTopNames(self, tree):
        """Зареєструвати імена блока пакета в порядку оголошення: типи та функції видимі в усьому файлі."""
        names = self.tabName['univ']['names']
        for i, d in enumerate(tree.topLevelDecl()):
            self.decls.append(d)
            if d.varDecl():
                kind, idents = 'var', d.varDecl().identList().IDENT()
            elif d.constDecl():
                kind, idents = 'const', [d.constDecl().IDENT()]
            elif d.typeDecl():
                kind, idents = 'type', [d.typeDecl().IDENT()]
            else:
                kind, idents = 'func', [d.funcDecl().IDENT()]
            for tok in idents:
                name = tok.getText()
                if name not in self.topDecl:
                    self.topDecl[name] = i
                    names[name] = (len(names), kind, 'pending', '-', '-')

    def declare(self, name, where, kind, typ, val, extra='-'):
        if self.cxt != 'univ':
            self.insertName(self.cxt, name, where, kind, typ, val, extra)
            return
        names = self.tabName['univ']['names']
        if self.topDecl.get(name) != self.curDecl:
            first = self.decls[self.topDecl[name]]
            self.fail('redeclared', where, 'повторне оголошення {0} в univ (вперше - в рядку {1})'
                      .format(name, first.start.line))
        if names[name][2] in ('pending', 'resolving'):
            names[name] = (names[name][0], kind, str(typ), val, extra)

    def startTopDecl(self, name):
        names = self.tabName['univ']['names']
        if self.cxt == 'univ' and self.passNo == 1 and self.topDecl.get(name) == self.curDecl \
                and names[name][2] == 'pending':
            a = names[name]
            names[name] = (a[0], a[1], 'resolving', a[3], a[4])

    def resolveTop(self, name):
        """Опрацювати оголошення блока пакета, що стоїть нижче, на вимогу (тип чи функцію використано раніше)."""
        saved = self.cxt, self.curDecl
        self.cxt, self.curDecl = 'univ', self.topDecl[name]
        self.topLevelDecl(self.decls[self.curDecl])
        self.cxt, self.curDecl = saved

    def topAttr(self, name):
        attr = self.tabName['univ']['names'][name]
        if attr[2] == 'pending':
            self.resolveTop(name)
            attr = self.tabName['univ']['names'][name]
        return attr

    # ------------------------------------------------------------ типи
    def isNamed(self, t):
        if not t or t in TYPES or t in SPECIAL or t[0] in '[*':
            return False
        attr = self.tabName['univ']['names'].get(t)
        return attr is not None and attr[1] == 'type'

    def underlying(self, t):
        if not self.isNamed(t):
            return str(t)
        attr = self.topAttr(t)
        if attr[2] == 'resolving':
            self.fail('field_error', self.decls[self.topDecl[t]], 'рекурсивне визначення типу {0}'.format(t))
        return attr[2]

    def isScalar(self, t):
        return self.underlying(t) in TYPES

    def elemType(self, arrType):
        u = self.underlying(arrType)
        return u[u.index(']') + 1:]

    def arrayLen(self, arrType):
        u = self.underlying(arrType)
        return int(u[1:u.index(']')])

    def fieldsOf(self, t):
        self.underlying(t)
        return self.topAttr(t)[4]

    def literalFits(self, v, t):
        if not v.lit:
            return False
        u = self.underlying(t)
        return v == u or (v == 'int' and u == 'float')

    def assignable(self, v, t):
        """Сумісність за присвоєнням значення типу v з типом t (специфікація, «Еквівалентність та сумісність типів»)."""
        if v == t:
            return True
        if v == 'int' and t == 'float':
            return True
        if self.isNamed(t) and self.literalFits(v, t):
            return True
        u = self.underlying(t)
        return self.isNamed(t) and u.startswith('[') and str(v).startswith('[') and v == u

    @staticmethod
    def baseOp(lU, op, rU):
        arith = lU in NUMERIC and rU in NUMERIC
        if op in ('+', '-', '*', '/', '**'):
            if arith:
                return 'int' if lU == rU == 'int' else 'float'
            if op == '+' and lU == rU == 'string':
                return 'string'
        elif op == '%':
            if lU == rU == 'int':
                return 'int'
        elif op in ('<', '<=', '>', '>='):
            if arith or lU == rU == 'string':
                return 'bool'
        elif op in ('==', '!='):
            if arith or (lU == rU and lU in ('string', 'bool')):
                return 'bool'
        elif op in ('&&', '||'):
            if lU == rU == 'bool':
                return 'bool'
        return 'type_error'

    def getTypeOp(self, lType, op, rType):
        if op == '=':
            return 'void' if self.assignable(rType, lType) else 'type_error'
        named = None
        if self.isNamed(lType) or self.isNamed(rType):
            if lType == rType or (self.isNamed(lType) and self.literalFits(rType, lType)):
                named = lType
            elif self.isNamed(rType) and self.literalFits(lType, rType):
                named = rType
            else:
                return 'type_error'
            lU = rU = self.underlying(named)
        else:
            lU, rU = str(lType), str(rType)
        typeRes = self.baseOp(lU, op, rU)
        if typeRes != 'type_error' and named and op not in REL_OPS:
            typeRes = named
        return typeRes

    def operandBase(self, lType, rType):
        lU, rU = self.underlying(lType), self.underlying(rType)
        if self.isNamed(lType) and not self.isNamed(rType):
            rU = lU
        elif self.isNamed(rType) and not self.isNamed(lType):
            lU = rU
        return lU if lU == rU else 'float'

    def convertVal(self, val, typ):
        if self.underlying(typ) == 'float' and type(val) is int:
            return float(val)
        return val

    def fold(self, op, l, r, base, where):
        """Значення константного виразу l op r; помилка обчислення - CE-10."""
        if op == '&&':
            return l and r
        if op == '||':
            return l or r
        if base == 'float':
            l, r = float(l), float(r)
        if op in REL_OPS:
            return {'==': l == r, '!=': l != r, '<': l < r, '<=': l <= r, '>': l > r, '>=': l >= r}[op]
        if base == 'string':
            return l + r
        if op in ('/', '%') and r == 0:
            self.fail('const_error', where, 'ділення на нуль у константному виразі')
        if base == 'int':
            if op == '+':
                v = l + r
            elif op == '-':
                v = l - r
            elif op == '*':
                v = l * r
            elif op == '/':
                v = idiv(l, r)
            elif op == '%':
                v = l - idiv(l, r) * r
            else:
                if r < 0:
                    self.fail('const_error', where, "від'ємний показник степеня {0} у цілочисловому константному виразі"
                              .format(r))
                v = INT_MAX + 1 if abs(l) > 1 and r > 64 else l ** r
            if not INT_MIN <= v <= INT_MAX:
                self.fail('const_error', where, 'переповнення int у константному виразі {0} {1} {2}'.format(l, op, r))
            return v
        try:
            v = {'+': lambda: l + r, '-': lambda: l - r, '*': lambda: l * r, '/': lambda: l / r,
                 '**': lambda: math.pow(l, r)}[op]()
        except (OverflowError, ValueError):
            v = math.inf
        if math.isinf(v) or math.isnan(v):
            self.fail('const_error', where, 'результат дійсної операції у константному виразі - нескінченність або NaN')
        return v

    def useValue(self, t, where, read=True):
        """Вираз використовується як значення: не виклик функції без результату (CE-15), не ім'я функції чи типу;
        для змінної - перевірка факту ініціації (попередження: змінна має нульове значення свого типу)."""
        if t == 'void':
            self.fail('void_value', where, 'виклик функції без результату використано як значення')
        if t.kind in ('func', 'type'):
            self.fail('type_error', where, "ім'я {0} {1} не є значенням"
                      .format('функції' if t.kind == 'func' else 'типу', t.name))
        if read and t.lvalue is not None:
            c, name = t.lvalue
            if c != 'univ' and not self.isInitVar(name, c):
                self.warn(where, 'змінна {0} використовується до присвоєння їй значення - буде використано '
                                 'нульове значення типу {1}'.format(name, self.tabName[c]['names'][name][2]))

    def binary(self, lType, op, rType, where):
        self.useValue(lType, where)
        self.useValue(rType, where)
        resType = self.getTypeOp(lType, op, rType)
        if resType == 'type_error':
            self.fail('type_error', where, 'оператор {0} не застосовний до операндів типів {1} і {2}'
                      .format(op, lType, rType))
        val = None
        if lType.val is not None and rType.val is not None:
            val = self.fold(op, lType.val, rType.val, self.operandBase(lType, rType), where)
        elif op in ('/', '%') and rType.val is not None and rType.val == 0:
            self.warn(where, 'ділення на нуль - під час виконання виникне помилка RE-01')
        return Ty(resType, val=val)

    # ------------------------------------------------------------ структура програми
    def analyze(self, tree):
        """Семантичний аналіз дерева розбору ProgramContext; помилка - виняток CompileError."""
        self.registerTopNames(tree)
        self.passNo = 1
        self.visitPackageClause(tree.packageClause())
        for d in tree.importDecl():
            self.visitImportDecl(d)
        for i, d in enumerate(self.decls):
            self.curDecl = i
            self.topLevelDecl(d)
        self.checkProgram(tree)
        self.passNo = 2
        for i, d in enumerate(self.decls):
            if d.funcDecl():
                self.curDecl = i
                self.visitFuncDecl(d.funcDecl())
        return self

    def visitPackageClause(self, ctx):
        if ctx.IDENT().getText() != 'main':
            self.fail('program_error', ctx.IDENT(), "ім'я пакета {0} відмінне від main".format(ctx.IDENT().getText()))

    def visitImportDecl(self, ctx):
        path = ctx.STRING_LIT().getText()
        if path != '"fmt"':
            self.fail('import_error', ctx.STRING_LIT(), 'імпорт шляху {0} - доступний лише пакет "fmt"'.format(path))
        if self.fmtImported:
            self.fail('import_error', ctx.STRING_LIT(), 'повторний імпорт "fmt"')
        self.fmtImported = True

    def topLevelDecl(self, d):
        """Прохід 1: оголошення блока пакета (функція - лише сигнатура); кожне опрацьовується один раз."""
        i = self.decls.index(d)
        if i in self.done:
            return
        if d.varDecl():
            self.visitVarDecl(d.varDecl())
        elif d.constDecl():
            self.visitConstDecl(d.constDecl())
        elif d.typeDecl():
            self.visitTypeDecl(d.typeDecl())
        else:
            self.funcSignature(d.funcDecl())
        self.done.add(i)

    def checkProgram(self, tree):
        """Функція main (CE-13) і рекурсивне включення структур (CE-12)."""
        names = self.tabName['univ']['names']
        main = names.get('main')
        if main is None or main[1] != 'func':
            self.fail('program_error', tree.stop, 'відсутня функція main')
        if main[4] or main[2] != 'void':
            self.fail('program_error', self.funcs['main'].IDENT(),
                      'функція main повинна бути без параметрів і без результату')

        def includes(t, target, seen):
            if t == target:
                return True
            u = self.underlying(t)
            if u.startswith('['):
                return includes(self.elemType(u), target, seen)
            if u == 'struct' and t not in seen:
                seen.add(t)
                return any(includes(ft, target, seen) for ft in self.fieldsOf(t).values())
            return False

        for name, attr in names.items():
            if attr[1] == 'type' and attr[2] == 'struct' and any(includes(ft, name, set()) for ft in attr[4].values()):
                self.fail('field_error', self.decls[self.topDecl[name]].typeDecl().IDENT(),
                          'структура {0} рекурсивно включає сама себе'.format(name))

    # ------------------------------------------------------------ оголошення
    def visitVarDecl(self, ctx):
        # VarDecl = var IdentList ( Type [ '=' ExpressionList ] | '=' ExpressionList )
        names = [(t.getText(), t) for t in ctx.identList().IDENT()]
        declType = self.visitType(ctx.type_()) if ctx.type_() else None
        exprs = self.visitExpressionList(ctx.expressionList()) if ctx.expressionList() else []
        self.checkDistinct(names)
        if exprs and len(exprs) != len(names):
            self.fail('type_error', ctx, 'кількість виразів ({0}) не дорівнює кількості імен ({1})'
                      .format(len(exprs), len(names)))
        ctx.varTypes = []
        for i, (name, tok) in enumerate(names):
            if not exprs:
                self.declare(name, tok, 'var', declType, 'undefined')
                ctx.varTypes.append(str(declType))
                continue
            e = exprs[i]
            self.useValue(e, tok)
            if self.cxt == 'univ' and e.val is None:
                self.fail('global_init', tok, 'ініціалізатор глобальної змінної {0} не є константним виразом'
                          .format(name))
            if declType is not None and not self.assignable(e, declType):
                self.fail('type_error', tok, 'змінній {0} типу {1} не можна присвоїти значення типу {2}'
                          .format(name, declType, e))
            typ = declType if declType is not None else str(e)
            if typ.startswith('*'):
                self.fail('type_error', tok, 'вказівник не можна зберегти в змінній {0}'.format(name))
            self.declare(name, tok, 'var', typ, 'assigned')
            ctx.varTypes.append(str(typ))
        return Ty('void')

    def checkDistinct(self, names):
        seen = set()
        for name, tok in names:
            if name in seen:
                self.fail('redeclared', tok, 'повторне оголошення {0} в {1}'.format(name, self.cxt))
            seen.add(name)

    def visitConstDecl(self, ctx):
        # ConstDecl = const Ident [ Type ] '=' Expression
        tok = ctx.IDENT()
        name = tok.getText()
        self.startTopDecl(name)
        declType = None
        if ctx.type_():
            declType = self.visitType(ctx.type_())
            if not self.isScalar(declType):
                self.fail('type_error', tok, 'константа {0} може мати лише скалярний тип, а не {1}'.format(name, declType))
        e = self.visitExpression(ctx.expression())
        self.useValue(e, tok)
        if e.val is None:
            self.fail('const_error', tok, 'ініціалізатор константи {0} не є константним виразом'.format(name))
        if declType is not None:
            if not self.assignable(e, declType):
                self.fail('type_error', tok, 'константі {0} типу {1} не можна надати значення типу {2}'
                          .format(name, declType, e))
            typ = declType
        else:
            typ = str(e)
            if not self.isScalar(typ):
                self.fail('type_error', tok, 'константа {0} може мати лише скалярний тип, а не {1}'.format(name, typ))
        self.declare(name, tok, 'const', typ, self.convertVal(e.val, typ))
        return Ty('void')

    def visitTypeDecl(self, ctx):
        # TypeDecl = type Ident ( Type | StructType )
        tok = ctx.IDENT()
        name = tok.getText()
        self.startTopDecl(name)
        if ctx.structType():
            under, extra = 'struct', self.visitStructType(ctx.structType())
        else:
            typ = self.visitType(ctx.type_())
            under = self.underlying(typ)
            extra = dict(self.fieldsOf(typ)) if under == 'struct' else '-'
        self.declare(name, tok, 'type', under, '-', extra)
        return Ty('void')

    def visitStructType(self, ctx):
        # StructType = struct '{' FieldList '}'
        fields = []
        for fd in ctx.fieldList().fieldDecl():                # FieldDecl = IdentList Type
            idents = [(t.getText(), t) for t in fd.identList().IDENT()]
            typ = self.visitType(fd.type_())
            fields += [(name, tok, typ) for name, tok in idents]
        result = {}
        for name, tok, typ in fields:
            if name in result:
                self.fail('field_error', tok, 'повторне поле {0} структури'.format(name))
            result[name] = typ
        return result

    def visitType(self, ctx):
        # Type = BasicType | TypeName | ArrayType
        if ctx.basicType():
            return ctx.basicType().getText()
        if ctx.typeName():
            tok = ctx.typeName().IDENT()
            name = tok.getText()
            c, attr, _ = self.findName(name, self.cxt)
            if c is None:
                self.fail('undeclared_variable', tok, 'тип {0} не оголошено'.format(name))
            if attr[1] != 'type':
                self.fail('type_error', tok, "ім'я {0} не є іменем типу".format(name))
            return name
        return self.visitArrayType(ctx.arrayType())

    def visitArrayType(self, ctx):
        # ArrayType = '[' Expression ']' Type
        n = self.visitExpression(ctx.expression())
        self.useValue(n, ctx)
        if n.val is None or self.underlying(n) != 'int':
            self.fail('array_error', ctx, 'довжина масиву не є константою типу int')
        if n.val <= 0:
            self.fail('array_error', ctx, 'довжина масиву {0} не є додатною'.format(n.val))
        return '[{0}]{1}'.format(n.val, self.visitType(ctx.type_()))

    # ------------------------------------------------------------ функції
    def params(self, ctx):
        """Параметри функції: [(ім'я, токен, тип)]; ParamType = [ '*' ] Type."""
        res = []
        if ctx.paramList():
            for g in ctx.paramList().paramGroup():
                idents = g.identList().IDENT()
                pt = g.paramType()
                typ = ('*' if pt.STAR() else '') + self.visitType(pt.type_())
                res += [(t.getText(), t, typ) for t in idents]
        return res

    def funcSignature(self, ctx):
        # FuncDecl = func Ident '(' [ ParamList ] ')' [ Type ] Block  - прохід 1: лише сигнатура
        tok = ctx.IDENT()
        name = tok.getText()
        self.startTopDecl(name)
        params = self.params(ctx)
        result = self.visitType(ctx.type_()) if ctx.type_() else 'void'
        self.declare(name, tok, 'func', result, '-', tuple(typ for _, _, typ in params))
        if name not in self.funcs:
            self.funcs[name] = ctx
        ctx.paramInfo = [(n, typ) for n, _, typ in params]
        ctx.result = result

    def visitFuncDecl(self, ctx):
        # прохід 2: тіло функції
        tok = ctx.IDENT()
        name = tok.getText()
        ctx.context = self.openContext(name)
        for pname, ptok, ptype in self.params(ctx):
            self.insertName(self.cxt, pname, ptok, 'param', ptype, 'assigned')
        self.currentFunc = (name, ctx.result)
        body = self.visitBlock(ctx.block(), False)
        if ctx.result != 'void' and not body.term:
            self.fail('return_error', tok, 'функція {0} з результатом {1} не завершується інструкцією return '
                                           'на кожному шляху виконання'.format(name, ctx.result))
        self.closeContext()
        self.currentFunc = None
        return body

    # ------------------------------------------------------------ інструкції
    def visitBlock(self, ctx, newScope=True):
        # Block = '{' StatementList '}'
        if newScope:
            self.openContext()
        res = self.visitStatementList(ctx.statementList())
        if newScope:
            self.closeContext()
        return res

    def visitStatementList(self, ctx):
        # StatementList = [ Statement StatementTail ]: тип послідовності інструкцій (розд. 3.2.3 методички КП 3)
        res = Ty('void', empty=True)
        for st in ctx.statement():
            res = self.visitStatement(st)
        return Ty('void', term=res.term, empty=res.empty)

    def visitStatement(self, ctx):
        # Statement = VarDecl | ConstDecl | IfStmt | ForStmt | ReturnStmt | IoStmt | Block | SimpleStmt
        c = ctx.getChild(0)
        if isinstance(c, KrokParser.VarDeclContext):
            return self.visitVarDecl(c)
        if isinstance(c, KrokParser.ConstDeclContext):
            return self.visitConstDecl(c)
        if isinstance(c, KrokParser.IfStmtContext):
            return self.visitIfStmt(c)
        if isinstance(c, KrokParser.ForStmtContext):
            return self.visitForStmt(c)
        if isinstance(c, KrokParser.ReturnStmtContext):
            return self.visitReturnStmt(c)
        if isinstance(c, KrokParser.IoStmtContext):
            return self.visitIoStmt(c)
        if isinstance(c, KrokParser.BlockContext):
            return self.visitBlock(c)
        form, t = self.visitSimpleStmt(c)
        if form == 'expr' and not t.call:
            self.fail('simple_stmt', c, 'інструкція-вираз {0} не є викликом функції'.format(srcText(c)))
        return Ty('void')

    def visitSimpleStmt(self, ctx):
        # SimpleStmt = Expression [ AssignOp Expression | IncDecOp ]
        # повертає (форма, тип): 'define' (x := e), 'assign', 'incdec' або 'expr'
        op = ctx.assignOp().getText() if ctx.assignOp() else ctx.incDecOp().getText() if ctx.incDecOp() else None
        left = ctx.expression(0)
        ident = simpleIdent(left)
        if op == ':=' and ident is not None:
            e = self.visitExpression(ctx.expression(1))
            self.useValue(e, ident)
            if str(e).startswith('*'):
                self.fail('type_error', ident, 'вказівник не можна зберегти в змінній {0}'.format(ident.getText()))
            self.declare(ident.getText(), ident, 'var', str(e), 'assigned')
            ctx.form, ctx.declType = 'define', str(e)
            return 'define', e
        lt = self.visitExpression(left)
        if op == ':=':
            self.fail('simple_stmt', ctx, 'ліва частина := ({0}) не є ідентифікатором'.format(srcText(left)))
        if op in ('=', '++', '--') and lt.lvalue is None:
            what = {'const': ' (константа)', 'func': " (ім'я функції)", 'type': " (ім'я типу)"}.get(lt.kind, '')
            if lt.kind == 'param' and str(lt).startswith('*'):
                what = ' (параметр-вказівник без розіменування)'
            self.fail('not_lvalue', ctx, '{0}{1} не є l-значенням'.format(srcText(left), what))
        if op == '=':
            right = self.visitExpression(ctx.expression(1))
            self.useValue(right, ctx)
            if self.getTypeOp(lt, '=', right) == 'type_error':
                self.fail('type_error', ctx, '{0} типу {1} не можна присвоїти значення типу {2}'
                          .format(srcText(left), lt, right))
            self.setAssigned(lt.lvalue)
            ctx.form = 'assign'
            return 'assign', lt
        if op in ('++', '--'):
            if self.underlying(lt) not in NUMERIC:
                self.fail('type_error', ctx, 'оператор {0} не застосовний до значення типу {1}'.format(op, lt))
            self.useValue(lt, ctx)
            self.setAssigned(lt.lvalue)
            ctx.form = 'incdec'
            return 'incdec', lt
        ctx.form = 'expr'
        return 'expr', lt

    def visitIfStmt(self, ctx):
        # IfStmt = if Expression Block [ else ( IfStmt | Block ) ]
        cond = self.visitExpression(ctx.expression())
        self.useValue(cond, ctx)
        if self.underlying(cond) != 'bool':
            self.fail('type_error', ctx, 'умова if має тип {0}, а не bool'.format(cond))
        thenRes, elseRes = self.visitBlock(ctx.block(0)), None
        if ctx.ifStmt():
            elseRes = self.visitIfStmt(ctx.ifStmt())
        elif ctx.block(1):
            elseRes = self.visitBlock(ctx.block(1))
        return Ty('void', term=elseRes is not None and thenRes.term and elseRes.term)

    def visitForStmt(self, ctx):
        # ForStmt = for ForHeader Block: неявний блок інструкції for
        self.openContext()
        self.visitForHeader(ctx.forHeader(), ctx)
        body = self.visitBlock(ctx.block())
        self.closeContext()
        return Ty('void') if body == 'void' else Ty('type_error')

    def visitForHeader(self, ctx, forCtx):
        # ForHeader = SimpleStmt [ ';' Expression ';' SimpleStmt ]
        form, t = self.visitSimpleStmt(ctx.simpleStmt(0))
        if ctx.expression() is None:                     # цикл з передумовою: for Expression Block
            if form != 'expr':
                self.fail('type_error', forCtx, 'умовою циклу for має бути вираз типу bool, а не інструкція {0}'
                          .format(srcText(ctx.simpleStmt(0))))
            self.useValue(t, forCtx)
            if self.underlying(t) != 'bool':
                self.fail('type_error', forCtx, 'умова for має тип {0}, а не bool'.format(t))
            return 'bool'
        if form == 'expr' and not t.call:
            self.fail('simple_stmt', forCtx, 'ініціалізація for {0} не є інструкцією'.format(srcText(ctx.simpleStmt(0))))
        cond = self.visitExpression(ctx.expression())
        self.useValue(cond, forCtx)
        if self.underlying(cond) != 'bool':
            self.fail('type_error', forCtx, 'умова for має тип {0}, а не bool'.format(cond))
        form, t = self.visitSimpleStmt(ctx.simpleStmt(1))
        if form == 'define':
            self.fail('simple_stmt', forCtx, 'оголошення := в інструкції наступного кроку for')
        if form == 'expr' and not t.call:
            self.fail('simple_stmt', forCtx, 'інструкція наступного кроку for {0} не є інструкцією'
                      .format(srcText(ctx.simpleStmt(1))))
        return 'bool'

    def visitReturnStmt(self, ctx):
        # ReturnStmt = return [ Expression ]
        name, result = self.currentFunc
        if ctx.expression():
            e = self.visitExpression(ctx.expression())
            self.useValue(e, ctx)
            if result == 'void':
                self.fail('return_error', ctx, 'return з виразом у функції {0} без результату'.format(name))
            if not self.assignable(e, result):
                self.fail('type_error', ctx, 'значення типу {0} несумісне з типом результату {1} функції {2}'
                          .format(e, result, name))
        elif result != 'void':
            self.fail('return_error', ctx, 'return без виразу у функції {0} з результатом {1}'.format(name, result))
        ctx.result = result
        return Ty('void', term=True)

    def visitIoStmt(self, ctx):
        # IoStmt = fmt '.' ( OutputCall | InputCall )
        if not self.fmtImported:
            self.fail('import_error', ctx, 'використання fmt без import "fmt"')
        if ctx.outputCall():
            return self.visitOutputCall(ctx.outputCall())
        return self.visitInputCall(ctx.inputCall())

    def visitOutputCall(self, ctx):
        # OutputCall = ( 'Print' | 'Println' ) '(' [ ExpressionList ] ')'
        args = self.visitExpressionList(ctx.expressionList()) if ctx.expressionList() else []
        for i, a in enumerate(args, 1):
            self.useValue(a, ctx)
            if not self.isScalar(a):
                self.fail('type_error', ctx, 'аргумент {0} fmt.{1} має тип {2}, а не скалярний'
                          .format(i, ctx.getChild(0).getText(), a))
        return Ty('void')

    def visitInputCall(self, ctx):
        # InputCall = 'Scan' '(' AddrExpr { ',' AddrExpr } ')'
        args = [self.visitAddrExpr(a) for a in ctx.addrExpr()]
        for i, a in enumerate(args, 1):
            if not self.isScalar(str(a)[1:]):
                self.fail('type_error', ctx, 'аргумент {0} fmt.Scan - змінна типу {1}, а не скалярного'.format(i, str(a)[1:]))
            self.setAssigned(a.lvalue)
        ctx.argTypes = [str(a)[1:] for a in args]
        return Ty('void')

    # ------------------------------------------------------------ вирази (кожен вузол отримує ctx.ty)
    def visitExpressionList(self, ctx):
        return [self.visitExpression(e) for e in ctx.expression()]

    def visitExpression(self, ctx):
        ctx.ty = self.visitOrExpr(ctx.orExpr())
        return ctx.ty

    def leftAssoc(self, ctx, operands, visitOperand):
        """Лівоасоціативні оператори: X { op X } (OrExpr, AndExpr, AddExpr, MulExpr)."""
        kids = ctx.children
        t = visitOperand(kids[0])
        for i in range(1, len(kids), 2):
            opNode = kids[i]
            t = self.binary(t, opNode.getText(), visitOperand(kids[i + 1]), opNode)
        ctx.ty = t
        return t

    def visitOrExpr(self, ctx):                          # OrExpr = AndExpr { '||' AndExpr }
        return self.leftAssoc(ctx, ctx.andExpr(), self.visitAndExpr)

    def visitAndExpr(self, ctx):                         # AndExpr = RelExpr { '&&' RelExpr }
        return self.leftAssoc(ctx, ctx.relExpr(), self.visitRelExpr)

    def visitRelExpr(self, ctx):                         # RelExpr = AddExpr [ RelOp AddExpr ]
        return self.leftAssoc(ctx, ctx.addExpr(), self.visitAddExpr)

    def visitAddExpr(self, ctx):                         # AddExpr = MulExpr { AddOp MulExpr }
        return self.leftAssoc(ctx, ctx.mulExpr(), self.visitMulExpr)

    def visitMulExpr(self, ctx):                         # MulExpr = UnaryExpr { MulOp UnaryExpr }
        return self.leftAssoc(ctx, ctx.unaryExpr(), self.visitUnaryExpr)

    def visitUnaryExpr(self, ctx):
        # UnaryExpr = UnaryOp UnaryExpr | PowerExpr
        if ctx.unaryOp() is None:
            ctx.ty = self.visitPowerExpr(ctx.powerExpr())
            return ctx.ty
        op = ctx.unaryOp().getText()
        t = self.visitUnaryExpr(ctx.unaryExpr())
        self.useValue(t, ctx)
        u = self.underlying(t)
        if (op == '!' and u != 'bool') or (op != '!' and u not in NUMERIC):
            self.fail('type_error', ctx, 'унарний оператор {0} не застосовний до типу {1}'.format(op, t))
        val = t.val
        if val is not None and op == '!':
            val = not val
        elif val is not None and op == '-':
            val = -val
            if u == 'int' and not INT_MIN <= val <= INT_MAX:
                self.fail('const_error', ctx, 'переповнення int у константному виразі -({0})'.format(t.val))
        ctx.ty = Ty(t, val=val, lit=t.lit and op != '!')
        return ctx.ty

    def visitPowerExpr(self, ctx):
        # PowerExpr = PrimaryExpr [ '**' UnaryExpr ]
        t = self.visitPrimaryExpr(ctx.primaryExpr())
        if ctx.POW():
            t = self.binary(t, '**', self.visitUnaryExpr(ctx.unaryExpr()), ctx.POW())
        ctx.ty = t
        return t

    def visitPrimaryExpr(self, ctx):
        # PrimaryExpr = Operand { Selector | Index | Arguments }
        t = self.visitOperand(ctx.operand())
        for suffix in ctx.children[1:]:
            if isinstance(suffix, KrokParser.SelectorContext):
                t = self.selector(suffix, t)
            elif isinstance(suffix, KrokParser.IndexContext):
                t = self.index(suffix, t)
            else:
                t = self.arguments(suffix, t, ctx)
            suffix.ty = t
        ctx.ty = t
        return t

    def selector(self, ctx, t):
        # Selector = '.' Ident
        self.useValue(t, ctx, False)
        field = ctx.IDENT().getText()
        if self.underlying(t) != 'struct':
            self.fail('field_error', ctx, 'звернення до поля {0} значення типу {1}, що не є структурою'.format(field, t))
        fields = self.fieldsOf(t)
        if field not in fields:
            self.fail('field_error', ctx, 'структура {0} не має поля {1}'.format(t, field))
        return Ty(fields[field], lvalue=t.lvalue)

    def index(self, ctx, t):
        # Index = '[' Expression ']'
        self.useValue(t, ctx, False)
        i = self.visitExpression(ctx.expression())
        self.useValue(i, ctx)
        if not self.underlying(t).startswith('['):
            self.fail('type_error', ctx, 'індексування значення типу {0}, що не є масивом'.format(t))
        if self.underlying(i) != 'int':
            self.fail('type_error', ctx, 'індекс має тип {0}, а не int'.format(i))
        n = self.arrayLen(t)
        if i.val is not None and not 0 <= i.val < n:
            self.fail('array_error', ctx, 'константний індекс {0} поза межами [0, {1}]'.format(i.val, n - 1))
        ctx.length = n
        return Ty(self.elemType(t), lvalue=t.lvalue)

    def arguments(self, ctx, t, primary):
        # Arguments = '(' [ ArgumentList ] ')'
        args = [self.visitArgument(a) for a in ctx.argumentList().argument()] if ctx.argumentList() else []
        if t.kind == 'func':
            ctx.isCall, ctx.func = True, t.name
            return self.callFunc(t.name, args, ctx)
        if t.kind == 'type':
            ctx.isCall, ctx.convType = False, t.name
            return self.conversion(t.name, args, ctx)
        callee = primary.start.getInputStream().getText(primary.start.start, ctx.start.start - 1)
        self.fail('call_error', ctx, 'виклик {0}, що не є функцією чи типом'.format(callee))

    def callFunc(self, name, args, where):
        """Виклик функції: кількість і типи аргументів (CE-08); тип виклику - тип результату функції."""
        idx, kind, result, val, params = self.topAttr(name)
        if len(args) != len(params):
            self.fail('call_error', where, 'функція {0} очікує аргументів: {1}, отримано: {2}'
                      .format(name, len(params), len(args)))
        for i, (a, p) in enumerate(zip(args, params), 1):
            if p.startswith('*'):
                if a != p:
                    self.fail('call_error', where, 'аргумент {0} функції {1} має бути адресою змінної типу {2} (&x), '
                                                   'а не значенням типу {3}'.format(i, name, p[1:], a))
                self.setAssigned(a.lvalue)
            else:
                if a.addr:
                    self.fail('call_error', where, 'аргумент {0} функції {1}: параметр типу {2} передається за '
                                                   'значенням, адреса недопустима'.format(i, name, p))
                self.useValue(a, where)
                if not self.assignable(a, p):
                    self.fail('call_error', where, 'аргумент {0} функції {1} типу {2} несумісний з параметром типу {3}'
                              .format(i, name, a, p))
        return Ty(result, call=True)

    def conversion(self, typ, args, where):
        """Явне приведення T(x) (специфікація, табл. «Допустимі явні приведення»); недопустиме - CE-06."""
        if len(args) != 1:
            self.fail('call_error', where, 'приведення до типу {0} потребує рівно одного аргументу'.format(typ))
        a = args[0]
        if a.addr:
            self.fail('conversion_error', where, 'недопустиме приведення адреси до типу {0}'.format(typ))
        self.useValue(a, where)
        uT, uA = self.underlying(typ), self.underlying(a)
        if uT not in TYPES or uA not in TYPES or not (uT == uA or (uT in NUMERIC and uA in NUMERIC)):
            self.fail('conversion_error', where, 'недопустиме явне приведення типу {0} до типу {1}'.format(a, typ))
        val = a.val
        if val is not None and uT == 'float':
            val = float(val)
        elif val is not None and uT == 'int':
            val = int(val)
            if not INT_MIN <= val <= INT_MAX:
                self.fail('const_error', where, 'значення {0} поза множиною значень int'.format(a.val))
        return Ty(typ, val=val)

    def visitArgument(self, ctx):
        # Argument = AddrExpr | Expression
        ctx.ty = self.visitAddrExpr(ctx.addrExpr()) if ctx.addrExpr() else self.visitExpression(ctx.expression())
        return ctx.ty

    def visitAddrExpr(self, ctx):
        # AddrExpr = '&' PrimaryExpr
        t = self.visitPrimaryExpr(ctx.primaryExpr())
        if t.lvalue is None:
            self.fail('not_lvalue', ctx, 'операнд & ({0}) не є адресованим виразом'.format(srcText(ctx.primaryExpr())))
        ctx.ty = Ty('*' + t, addr=True, lvalue=t.lvalue)
        return ctx.ty

    def visitOperand(self, ctx):
        # Operand = Literal | Ident | Dereference | Conversion | LenCall | ArrayLit | '(' Expression ')'
        if ctx.literal():
            t = self.visitLiteral(ctx.literal())
        elif ctx.IDENT():
            t = self.identOperand(ctx.IDENT())
        elif ctx.dereference():
            t = self.visitDereference(ctx.dereference())
        elif ctx.conversion():
            t = self.visitConversion(ctx.conversion())
        elif ctx.lenCall():
            t = self.visitLenCall(ctx.lenCall())
        elif ctx.arrayLit():
            t = self.visitArrayLit(ctx.arrayLit())
        else:
            t = self.visitExpression(ctx.expression())   # дужки зберігають тип і атрибути, зокрема l-значення
        ctx.ty = t
        return t

    def identOperand(self, tok):
        name = tok.getText()
        c, attr, contexts = self.findName(name, self.cxt)
        if c is None:
            self.fail('undeclared_variable', tok, "ім'я {0} не оголошено (переглянуто контексти {1})"
                      .format(name, contexts))
        idx, kind, typ, val, extra = attr
        if typ in ('pending', 'resolving') and kind in ('var', 'const'):
            if kind == 'const' and typ == 'resolving':
                self.fail('const_error', tok, 'циклічне визначення константи {0}'.format(name))
            if kind == 'var' or self.topDecl[name] >= self.curDecl:
                self.fail('undeclared_variable', tok, "ім'я {0} використано до свого оголошення в рядку {1}"
                          .format(name, self.decls[self.topDecl[name]].start.line))
            idx, kind, typ, val, extra = self.topAttr(name)
        if kind in ('var', 'param'):
            return Ty(typ, kind=kind, name=name, lvalue=None if typ.startswith('*') else (c, name))
        if kind == 'const':
            return Ty(typ, kind=kind, name=name, val=val)
        return Ty(kind, kind=kind, name=name)

    def visitLiteral(self, ctx):
        # Literal = IntLit | FloatLit | StringLit | BoolLit
        lex = ctx.getText()
        if ctx.INT_LIT():
            typ, val = 'int', int(lex)
            if val > INT_MAX:
                self.fail('const_error', ctx, 'значення цілого літерала {0} поза множиною значень int'.format(lex))
        elif ctx.FLOAT_LIT():
            typ, val = 'float', float(lex)
            if math.isinf(val):
                self.fail('const_error', ctx, 'значення дійсного літерала {0} поза множиною значень float'.format(lex))
        elif ctx.STRING_LIT():
            typ, val = 'string', strValue(lex)
        else:
            typ, val = 'bool', lex == 'true'
        return Ty(typ, val=val, lit=True)

    def visitDereference(self, ctx):
        # Dereference = '*' Ident
        tok = ctx.IDENT()
        name = tok.getText()
        c, attr, _ = self.findName(name, self.cxt)
        if c is None:
            self.fail('undeclared_variable', tok, "ім'я {0} не оголошено".format(name))
        typ = attr[2]
        if attr[1] != 'param' or not typ.startswith('*'):
            self.fail('type_error', ctx, 'розіменування * застосовне лише до параметра-вказівника, а {0} має тип {1}'
                      .format(name, typ))
        return Ty(typ[1:], lvalue=(c, name))

    def visitConversion(self, ctx):
        # Conversion = BasicType '(' Expression ')'
        typ = ctx.basicType().getText()
        e = self.visitExpression(ctx.expression())
        return self.conversion(typ, [e], ctx)

    def visitLenCall(self, ctx):
        # LenCall = len '(' Expression ')': для масиву - константний вираз, якщо аргумент не містить виклику функції
        e = self.visitExpression(ctx.expression())
        self.useValue(e, ctx, False)
        u = self.underlying(e)
        if u.startswith('['):
            ctx.length = self.arrayLen(u)
            ctx.evalArg = containsCall(ctx.expression())
            return Ty('int', val=None if ctx.evalArg else ctx.length)
        if u == 'string':
            ctx.evalArg = True
            return Ty('int', val=None if e.val is None else len(e.val))
        self.fail('type_error', ctx, 'len застосовний лише до масиву або рядка, а не до значення типу {0}'.format(e))

    def visitArrayLit(self, ctx):
        # ArrayLit = ArrayType LiteralValue
        typ = self.visitArrayType(ctx.arrayType())
        return Ty(typ, val=self.literalValue(ctx.literalValue(), typ))

    def literalValue(self, ctx, arrType):
        # LiteralValue = '{' [ Element ElementTail ] '}'
        elem, n = self.elemType(arrType), self.arrayLen(arrType)
        elems = [self.element(e, elem) for e in ctx.element()]
        if len(elems) > n:
            self.fail('array_error', ctx, 'літерал масиву {0} містить {1} елементів - більше, ніж {2}'
                      .format(arrType, len(elems), n))
        ctx.arrType, ctx.elemType = arrType, elem
        if all(e.val is not None for e in elems):
            return tuple(self.convertVal(e.val, elem) for e in elems)
        return None

    def element(self, ctx, elem):
        # Element = Expression | LiteralValue
        if ctx.literalValue():
            if not self.underlying(elem).startswith('['):
                self.fail('type_error', ctx, 'список значень у фігурних дужках можливий лише для елементів-масивів, '
                                             'а не типу {0}'.format(elem))
            ctx.ty = Ty(elem, val=self.literalValue(ctx.literalValue(), elem))
            return ctx.ty
        e = self.visitExpression(ctx.expression())
        self.useValue(e, ctx)
        if not self.assignable(e, elem):
            self.fail('type_error', ctx, 'елемент типу {0} несумісний з типом елементів масиву {1}'.format(e, elem))
        ctx.ty = e
        return e

    # ------------------------------------------------------------ таблиця імен: друк (як у КП 3)
    def printTabNames(self, out=sys.stdout):
        def showVal(kind, val):
            if kind != 'const':
                return str(val)
            if isinstance(val, bool):
                return 'true' if val else 'false'
            if isinstance(val, str):
                return '"' + val.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n') \
                                .replace('\t', '\\t').replace('\r', '\\r') + '"'
            return repr(val)

        def showExtra(extra):
            if isinstance(extra, tuple):
                return '(' + ', '.join(extra) + ')'
            if isinstance(extra, dict):
                return '{' + '; '.join('{0} {1}'.format(n, t) for n, t in extra.items()) + '}'
            return extra

        print("Таблиця імен: контекст (охоплюючий контекст, рівень блока); ім'я, номер у блоці, клас, тип, "
              "значення, параметри", file=out)
        for c, rec in self.tabName.items():
            if not rec['names']:
                continue
            print('{0} (declIn={1}, рівень={2})'.format(c, rec['declIn'], rec['level']), file=out)
            for name, (idx, kind, typ, val, extra) in rec['names'].items():
                print('  {0:<10} {1:>2}  {2:<6} {3:<12} {4:<10} {5}'.format(
                    name, idx, kind, typ, showVal(kind, val), showExtra(extra)), file=out)
