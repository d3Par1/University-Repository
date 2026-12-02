# Інтерпретатор програм мовою Krok: обхід дерева розбору, побудованого аналізатором ANTLR4 і позначеного
# семантичним аналізатором (krok_semantic.py). Клас Interpreter успадковує згенерований KrokParserVisitor.
# Модель пам'яті (специфікація, «Час життя та керування пам'яттю»): глобальні змінні - словник globals, фрейм
# виклику - стек словників-блоків (новий екземпляр змінних блоку на кожне виконання блоку); масив - список,
# структура - словник полів; параметр-вказівник *T - об'єкт Ref (контейнер і ключ змінної викликача).
# Помилки часу виконання RE-01...RE-09 - виняток KrokRuntimeError з позицією рядок:стовпчик.
import math
import re
import sys

from KrokParser import KrokParser
from KrokParserVisitor import KrokParserVisitor
from krok_semantic import INT_MIN, INT_MAX, idiv, pos

MAX_DEPTH = 150000          # глибина викликів (специфікація: не менше 10 000), перевищення - RE-06
WHITE = ' \t\r\n'           # пробільні символи для fmt.Scan
INT_WORD = re.compile(r'[+-]?[0-9]+')
FLOAT_WORD = re.compile(r'[+-]?([0-9]+(\.[0-9]*)?([eE][+-]?[0-9]+)?|\.[0-9]+([eE][+-]?[0-9]+)?)')
CHAIN = (KrokParser.ExpressionContext, KrokParser.OrExprContext, KrokParser.AndExprContext,
         KrokParser.RelExprContext, KrokParser.AddExprContext, KrokParser.MulExprContext,
         KrokParser.UnaryExprContext, KrokParser.PowerExprContext, KrokParser.PrimaryExprContext)


class KrokRuntimeError(Exception):
    """Помилка часу виконання: повідомлення runtime error RE-NN at рядок:стовпчик: опис (специфікація)."""
    def __init__(self, code, where, desc):
        super().__init__(desc)
        self.code, self.desc = code, desc
        self.line, self.col = pos(where)

    def __str__(self):
        return 'runtime error {0} at {1}:{2}: {3}'.format(self.code, self.line, self.col, self.desc)


class Return(Exception):
    """Інструкція return: значення виклику передається до точки виклику."""
    def __init__(self, value):
        super().__init__()
        self.value = value


class Ref:
    """Адреса змінної (параметр-вказівник): контейнер - словник блоку, список-масив чи словник-структура."""
    __slots__ = ('box', 'key')

    def __init__(self, box, key):
        self.box, self.key = box, key


def clone(v):
    """Копія значення: масиви і структури копіюються поелементно (семантика значень)."""
    t = type(v)
    if t is list:
        return [clone(x) for x in v] if v and type(v[0]) in (list, dict) else v[:]
    if t is dict:
        return {k: clone(x) for k, x in v.items()}
    return v


def copyInto(dst, src):
    """Присвоєння масиву чи структури на місці: змінна зберігає свою пам'ять, тому вказівники на її
    елементи та поля залишаються дійсними."""
    items = enumerate(src) if type(dst) is list else src.items()
    for k, x in items:
        if type(dst[k]) in (list, dict):
            copyInto(dst[k], x)
        else:
            dst[k] = x


def show(v):
    """Текстове представлення значення для fmt.Print/Println (специфікація, «Інструкції введення та виведення»):
    float - найкоротший запис, що однозначно відновлює значення; 1e-4 <= |x| < 1e16 - звичайна форма з крапкою,
    інакше - експоненційна (1e+16, 2.5e-05). Саме за цими правилами працює repr() Python."""
    t = type(v)
    if t is bool:
        return 'true' if v else 'false'
    if t is float:
        return repr(v)
    return str(v)


class Interpreter(KrokParserVisitor):
    def __init__(self, sem, stdin=None, stdout=None):
        self.sem = sem
        self.inp = stdin if stdin is not None else sys.stdin
        self.out = stdout if stdout is not None else sys.stdout
        self.globals = {}
        self.scopes = []            # блоки поточного фрейму (словники змінних), від зовнішнього до внутрішнього
        self.depth = 0
        self.buf, self.bufPos = '', 0
        self.zeroCache, self.floatCache = {}, {}
        K = KrokParser
        self.E = {K.OrExprContext: self.visitOrExpr, K.AndExprContext: self.visitAndExpr,
                  K.RelExprContext: self.visitRelExpr, K.AddExprContext: self.visitAddExpr,
                  K.MulExprContext: self.visitMulExpr, K.UnaryExprContext: self.visitUnaryExpr,
                  K.PowerExprContext: self.visitPowerExpr, K.PrimaryExprContext: self.visitPrimaryExpr,
                  K.OperandContext: self.visitOperand, K.DereferenceContext: self.visitDereference,
                  K.ConversionContext: self.visitConversion, K.LenCallContext: self.visitLenCall,
                  K.ArrayLitContext: self.visitArrayLit, K.LiteralContext: self.visitLiteral}
        self.S = {K.VarDeclContext: self.visitVarDecl, K.ConstDeclContext: self.visitConstDecl,
                  K.IfStmtContext: self.visitIfStmt, K.ForStmtContext: self.visitForStmt,
                  K.ReturnStmtContext: self.visitReturnStmt, K.IoStmtContext: self.visitIoStmt,
                  K.BlockContext: self.visitBlock, K.SimpleStmtContext: self.visitSimpleStmt}

    # ------------------------------------------------------------ типи та значення
    def isFloat(self, t):
        r = self.floatCache.get(t)
        if r is None:
            r = self.floatCache[t] = self.sem.underlying(t) == 'float'
        return r

    def widen(self, v, toType):
        """Неявне розширення int -> float (специфікація, «Неявне приведення»)."""
        if type(v) is int and self.isFloat(toType):
            return float(v)
        return v

    def zero(self, t):
        """Нульове значення типу: 0, 0.0, false, "", масив і структура з нульових значень."""
        tpl = self.zeroCache.get(t)
        if tpl is None:
            tpl = self.zeroCache[t] = self.makeZero(t)
        return clone(tpl)

    def makeZero(self, t):
        sem = self.sem
        u = sem.underlying(t)
        if u.startswith('['):
            return [self.makeZero(sem.elemType(u)) for _ in range(sem.arrayLen(u))]
        if u == 'struct':
            return {f: self.makeZero(ft) for f, ft in sem.fieldsOf(t).items()}
        return {'int': 0, 'float': 0.0, 'bool': False, 'string': ''}[u]

    def lookup(self, name):
        """Блок, що містить змінну name: пошук від найглибшого блоку фрейму до глобальних змінних."""
        for s in reversed(self.scopes):
            if name in s:
                return s
        return self.globals

    # ------------------------------------------------------------ програма
    def visitProgram(self, ctx):
        """Модель виконання: ініціалізація глобальних змінних у порядку оголошення, потім виклик main."""
        for d in ctx.topLevelDecl():
            if d.varDecl():
                self.visitVarDecl(d.varDecl(), self.globals)
        self.call('main', [], ctx)

    def call(self, name, args, where):
        """Виклик функції: новий фрейм (блок параметрів), виконання тіла до return або до кінця тіла."""
        f = self.sem.funcs[name]
        if self.depth >= MAX_DEPTH:
            raise KrokRuntimeError('RE-06', where, 'stack overflow')
        saved = self.scopes
        self.scopes = [{p: a for (p, _), a in zip(f.paramInfo, args)}]
        self.depth += 1
        try:
            self.visitStatementList(f.block().statementList())
            return None
        except Return as r:
            return r.value
        finally:
            self.scopes = saved
            self.depth -= 1

    # ------------------------------------------------------------ інструкції
    def visitStatementList(self, ctx):
        S = self.S
        for st in ctx.statement():
            c = st.children[0]
            S[c.__class__](c)

    def visitBlock(self, ctx):
        self.scopes.append({})
        try:
            self.visitStatementList(ctx.statementList())
        finally:
            self.scopes.pop()

    def visitVarDecl(self, ctx, scope=None):
        scope = self.scopes[-1] if scope is None else scope
        names = [t.getText() for t in ctx.identList().IDENT()]
        if ctx.expressionList():
            # вирази обчислюються зліва направо до того, як імена стають видимими
            vals = [clone(self.widen(self.value(e), t)) for e, t in zip(ctx.expressionList().expression(), ctx.varTypes)]
        else:
            vals = [self.zero(t) for t in ctx.varTypes]
        for n, v in zip(names, vals):
            scope[n] = v

    def visitConstDecl(self, ctx):
        pass                                             # значення константи підставив семантичний аналізатор

    def visitSimpleStmt(self, ctx):
        form = ctx.form
        if form == 'define':                             # x := e
            v = clone(self.value(ctx.expression(1)))
            self.scopes[-1][ctx.expression(0).getText()] = v
        elif form == 'assign':                           # v = e: спочатку індекси лівої частини, потім e
            left = ctx.expression(0)
            box, key = self.ref(left)
            v = self.widen(self.value(ctx.expression(1)), left.ty)
            if type(box[key]) in (list, dict):
                copyInto(box[key], v)
            else:
                box[key] = v
        elif form == 'incdec':                           # v++ / v-- з однократним обчисленням v
            box, key = self.ref(ctx.expression(0))
            op = ctx.incDecOp()
            v = box[key]
            if type(v) is int:
                v = v + 1 if op.INC() else v - 1
                if not INT_MIN <= v <= INT_MAX:
                    raise KrokRuntimeError('RE-02', op, 'integer overflow')
            else:
                v = self.checkFloat(v + 1.0 if op.INC() else v - 1.0, op)
            box[key] = v
        else:                                            # виклик функції; результат відкидається
            self.value(ctx.expression(0))

    def visitIfStmt(self, ctx):
        if self.value(ctx.expression()):
            self.visitBlock(ctx.block(0))
        elif ctx.ifStmt() is not None:
            self.visitIfStmt(ctx.ifStmt())
        elif ctx.block(1) is not None:
            self.visitBlock(ctx.block(1))

    def visitForStmt(self, ctx):
        h, body = ctx.forHeader(), ctx.block()
        self.scopes.append({})                           # неявний блок інструкції for
        try:
            if h.expression() is None:                   # for E B
                cond = h.simpleStmt(0).expression(0)
                while self.value(cond):
                    self.visitBlock(body)
            else:                                        # for S1; E; S2 B
                self.visitSimpleStmt(h.simpleStmt(0))
                cond, post = h.expression(), h.simpleStmt(1)
                while self.value(cond):
                    self.visitBlock(body)
                    self.visitSimpleStmt(post)
        finally:
            self.scopes.pop()

    def visitReturnStmt(self, ctx):
        e = ctx.expression()
        raise Return(None if e is None else clone(self.widen(self.value(e), ctx.result)))

    def visitIoStmt(self, ctx):
        out = ctx.outputCall()
        if out is not None:
            # аргументи обчислюються до виведення; Print - без роздільників, Println - через пробіл і '\n'
            vals = [show(self.value(e)) for e in out.expressionList().expression()] if out.expressionList() else []
            self.out.write(''.join(vals) if out.PRINT() else ' '.join(vals) + '\n')
            return
        inp = ctx.inputCall()
        for a, t in zip(inp.addrExpr(), inp.argTypes):   # кожне значення одразу присвоюється змінній
            box, key = self.ref(a.primaryExpr())
            box[key] = self.scan(t, a)

    # ------------------------------------------------------------ введення
    def word(self, where):
        """Наступне слово потоку введення (найдовша послідовність непробільних символів); кінець - RE-08."""
        self.out.flush()                                 # запрошення до введення з'являється до очікування даних
        while True:
            buf, i = self.buf, self.bufPos
            while i < len(buf) and buf[i] in WHITE:
                i += 1
            if i < len(buf):
                j = i
                while j < len(buf) and buf[j] not in WHITE:
                    j += 1
                self.bufPos = j
                return buf[i:j]
            line = self.inp.readline()
            if not line:
                raise KrokRuntimeError('RE-08', where, 'unexpected end of input')
            self.buf, self.bufPos = line, 0

    def scan(self, t, where):
        w = self.word(where)
        u = self.sem.underlying(t)
        try:
            if u == 'int' and INT_WORD.fullmatch(w):
                v = int(w)
                if INT_MIN <= v <= INT_MAX:
                    return v
            elif u == 'float' and FLOAT_WORD.fullmatch(w):
                v = float(w)
                if not math.isinf(v):
                    return v
            elif u == 'bool' and w in ('true', 'false'):
                return w == 'true'
            elif u == 'string':
                return w
        except ValueError:
            pass
        raise KrokRuntimeError('RE-07', where, 'cannot convert "{0}" to {1}'.format(w, u))

    # ------------------------------------------------------------ вирази
    def value(self, ctx):
        """Значення виразу: константний вираз обчислив семантичний аналізатор (ty.val), інакше - вузол, до якого
        веде ланцюжок вузлів з одним нащадком (Expression -> OrExpr -> ... -> PrimaryExpr -> Operand)."""
        v = ctx.ty.val
        if v is not None and type(v) is not tuple:
            return v
        try:
            node = ctx.fast
        except AttributeError:
            node = ctx
            while isinstance(node, CHAIN) and len(node.children) == 1:
                node = node.children[0]
            if isinstance(node, KrokParser.OperandContext) and len(node.children) == 1 \
                    and not hasattr(node.children[0], 'symbol'):
                node = node.children[0]
            ctx.fast = node
        return self.E[node.__class__](node)

    def checkFloat(self, v, where):
        if math.isinf(v) or math.isnan(v):
            raise KrokRuntimeError('RE-03', where, 'float overflow')
        return v

    def visitOrExpr(self, ctx):                          # || за скороченою схемою
        kids = ctx.children
        v = self.value(kids[0])
        for i in range(2, len(kids), 2):
            if v:
                return v
            v = self.value(kids[i])
        return v

    def visitAndExpr(self, ctx):                         # && за скороченою схемою
        kids = ctx.children
        v = self.value(kids[0])
        for i in range(2, len(kids), 2):
            if not v:
                return v
            v = self.value(kids[i])
        return v

    def visitRelExpr(self, ctx):
        kids = ctx.children
        l, r = self.value(kids[0]), self.value(kids[2])
        if type(l) is float or type(r) is float:         # змішані операнди: int розширюється до float
            l, r = float(l), float(r)
        op = kids[1].getText()
        if op == '==':
            return l == r
        if op == '!=':
            return l != r
        if op == '<':
            return l < r
        if op == '<=':
            return l <= r
        if op == '>':
            return l > r
        return l >= r

    def visitAddExpr(self, ctx):
        return self.leftAssoc(ctx)

    def visitMulExpr(self, ctx):
        return self.leftAssoc(ctx)

    def leftAssoc(self, ctx):
        kids = ctx.children
        v = self.value(kids[0])
        for i in range(1, len(kids), 2):
            v = self.arith(kids[i], v, self.value(kids[i + 1]))
        return v

    def arith(self, opNode, l, r):
        """Бінарна арифметична операція: int (RE-01, RE-02), float (RE-01, RE-03) або конкатенація рядків."""
        op = opNode.getText()
        tl, tr = type(l), type(r)
        if tl is str:
            return l + r
        if tl is int and tr is int:
            if op == '+':
                v = l + r
            elif op == '-':
                v = l - r
            elif op == '*':
                v = l * r
            else:
                if r == 0:
                    raise KrokRuntimeError('RE-01', opNode, 'division by zero')
                v = idiv(l, r) if op == '/' else l - idiv(l, r) * r
            if not INT_MIN <= v <= INT_MAX:
                raise KrokRuntimeError('RE-02', opNode, 'integer overflow')
            return v
        l, r = float(l), float(r)
        if op == '+':
            v = l + r
        elif op == '-':
            v = l - r
        elif op == '*':
            v = l * r
        else:
            if r == 0.0:
                raise KrokRuntimeError('RE-01', opNode, 'division by zero')
            v = l / r
        return self.checkFloat(v, opNode)

    def visitUnaryExpr(self, ctx):
        op = ctx.unaryOp()
        v = self.value(ctx.unaryExpr())
        if op.NOT():
            return not v
        if op.PLUS():
            return v
        if type(v) is int:
            if v == INT_MIN:
                raise KrokRuntimeError('RE-02', op, 'integer overflow')
        return -v

    def visitPowerExpr(self, ctx):
        l, r = self.value(ctx.primaryExpr()), self.value(ctx.unaryExpr())
        opNode = ctx.POW()
        if type(l) is int and type(r) is int:
            if r < 0:
                raise KrokRuntimeError('RE-05', opNode, 'negative exponent {0}'.format(r))
            v = INT_MAX + 1 if abs(l) > 1 and r > 64 else l ** r
            if not INT_MIN <= v <= INT_MAX:
                raise KrokRuntimeError('RE-02', opNode, 'integer overflow')
            return v
        try:
            v = math.pow(float(l), float(r))             # pow стандарту IEEE 754
        except (OverflowError, ValueError, ZeroDivisionError):
            raise KrokRuntimeError('RE-03', opNode, 'float overflow')
        return self.checkFloat(v, opNode)

    def visitPrimaryExpr(self, ctx):
        # PrimaryExpr = Operand { Selector | Index | Arguments }
        kids = ctx.children
        operand = kids[0]
        v = None if operand.ty.kind in ('func', 'type') else self.value(operand)
        for s in kids[1:]:
            cls = s.__class__
            if cls is KrokParser.SelectorContext:
                v = v[s.IDENT().getText()]
            elif cls is KrokParser.IndexContext:
                v = v[self.checkIndex(s, len(v))]
            elif s.isCall:
                v = self.call(s.func, self.arguments(s), ctx)
            else:                                        # T(x) для користувацького типу T
                arg = s.argumentList().argument(0).expression()
                v = self.convert(self.value(arg), s.convType, ctx)
        return v

    def checkIndex(self, s, n):
        i = self.value(s.expression())
        if not 0 <= i < n:
            raise KrokRuntimeError('RE-04', s, 'index {0} out of range [0, {1}]'.format(i, n - 1))
        return i

    def arguments(self, s):
        """Аргументи виклику зліва направо: &x - адреса (Ref), параметр-вказівник передається далі,
        параметру-значенню - копія значення (з розширенням int -> float)."""
        f = self.sem.funcs[s.func]
        args = []
        if s.argumentList():
            for a, (_, ptype) in zip(s.argumentList().argument(), f.paramInfo):
                if a.addrExpr() is not None:
                    args.append(Ref(*self.ref(a.addrExpr().primaryExpr())))
                elif ptype[0] == '*':
                    args.append(self.value(a.expression()))
                else:
                    args.append(clone(self.widen(self.value(a.expression()), ptype)))
        return args

    def convert(self, v, typ, where):
        """Явне приведення (специфікація, табл. «Допустимі явні приведення»); int(x) поза множиною int - RE-09."""
        u = self.sem.underlying(typ)
        if u == 'float':
            return float(v)
        if u == 'int' and type(v) is float:
            v = math.trunc(v)
            if not INT_MIN <= v <= INT_MAX:
                raise KrokRuntimeError('RE-09', where, 'value out of int range')
        return v

    def visitOperand(self, ctx):
        # Ident або '(' Expression ')'
        tok = ctx.IDENT()
        if tok is not None:
            name = tok.getText()
            return self.lookup(name)[name]
        return self.value(ctx.expression())

    def visitDereference(self, ctx):
        name = ctx.IDENT().getText()
        r = self.lookup(name)[name]
        return r.box[r.key]

    def visitConversion(self, ctx):
        return self.convert(self.value(ctx.expression()), ctx.basicType().getText(), ctx)

    def visitLenCall(self, ctx):
        v = self.value(ctx.expression())                 # аргумент з викликом функції обчислюється
        return len(v)                                    # масив: N; рядок: кількість символів Unicode

    def visitArrayLit(self, ctx):
        return self.literalValue(ctx.literalValue())

    def literalValue(self, ctx):
        """Літерал масиву: перші k елементів - значення списку, решта - нульові значення."""
        arr = self.zero(ctx.arrType)
        for i, el in enumerate(ctx.element()):
            if el.literalValue() is not None:
                arr[i] = self.literalValue(el.literalValue())
            else:
                arr[i] = clone(self.widen(self.value(el.expression()), ctx.elemType))
        return arr

    def visitLiteral(self, ctx):
        return ctx.parentCtx.ty.val

    # ------------------------------------------------------------ l-значення
    def ref(self, node):
        """Адреса l-значення (контейнер, ключ): змінна, *p, a[i], s.f; індекси обчислюються зліва направо."""
        while isinstance(node, CHAIN) and len(node.children) == 1:
            node = node.children[0]
        if isinstance(node, KrokParser.PrimaryExprContext):
            box, key = self.ref(node.children[0])
            for s in node.children[1:]:
                container = box[key]
                if s.__class__ is KrokParser.SelectorContext:
                    box, key = container, s.IDENT().getText()
                else:
                    box, key = container, self.checkIndex(s, len(container))
            return box, key
        # Operand
        tok = node.IDENT()
        if tok is not None:
            name = tok.getText()
            return self.lookup(name), name
        if node.dereference() is not None:
            name = node.dereference().IDENT().getText()
            r = self.lookup(name)[name]
            return r.box, r.key
        return self.ref(node.expression())
