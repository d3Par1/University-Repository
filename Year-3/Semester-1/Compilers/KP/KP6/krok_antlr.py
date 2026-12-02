"""КП 6. Автоматизація побудови транслятора засобами ANTLR4.

Прикладна програма мовою Python, що використовує лексичний і синтаксичний аналізатори мови Krok, згенеровані
ANTLR4 (ціль Python 3) з граматик grammar/KrokLexer.g4 і grammar/KrokParser.g4, - інтерпретатор мови Krok:
  1) лексичний аналіз - KrokLexer (згенерований); лексичні помилки - токени ERR_* граматики (CE-01);
  2) синтаксичний аналіз - KrokParser (згенерований), дерево розбору; перша помилка - CE-02;
  3) семантичний аналіз - krok_semantic.Semantic (нащадок згенерованого KrokParserVisitor), CE-03...CE-17;
  4) виконання програми - krok_interp.Interpreter (нащадок KrokParserVisitor), RE-01...RE-09.

Запуск:  python krok_antlr.py <файл.krok> [--tokens] [--tree] [--table] [--check]
  --tokens  потік токенів (як grun -tokens)    --tree   дерево розбору (як grun -tree)
  --table   таблиця імен                       --check  лише аналіз, без виконання (з попередженнями)
Коди завершення: 0 - успіх, 1 - помилка трансляції CE-NN, 2 - помилка часу виконання RE-NN (специфікація).
"""
import os
import sys
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'gen'))
from antlr4 import CommonTokenStream, InputStream, Token
from antlr4.error.ErrorListener import ErrorListener
from KrokLexer import KrokLexer
from KrokParser import KrokParser
from krok_semantic import CompileError, Semantic
from krok_interp import Interpreter, KrokRuntimeError, MAX_DEPTH

LEX_ERRORS = {
    KrokLexer.ERR_LEADING_ZERO: 'ведучий нуль у цілому літералі {0}',
    KrokLexer.ERR_EXPONENT: 'неправильна експонента в літералі {0}',
    KrokLexer.ERR_NUMBER_LETTER: 'ідентифікатор не може починатися з цифри: {0}',
    KrokLexer.ERR_CHAR: 'недопустимий символ {0}',
}
SYNTAX_WORDS = [('mismatched input', 'неочікуваний токен'), ('extraneous input', 'зайвий токен'),
                ('no viable alternative at input', 'неможливо розібрати'), ('missing', 'пропущено'),
                ('expecting', 'очікувалось'), (' at ', ' перед ')]


class SyntaxErrorListener(ErrorListener):
    """Перша синтаксична помилка зупиняє аналіз (CE-02); повідомлення ANTLR перекладено українською."""
    def syntaxError(self, recognizer, offendingSymbol, line, column, msg, e):
        for en, uk in SYNTAX_WORDS:
            msg = msg.replace(en, uk)
        if offendingSymbol is not None and offendingSymbol.type == KrokLexer.SEMI and offendingSymbol.text != ';':
            # вставлена ';' має текст символу кінця рядка; ANTLR показує його як '\n'
            msg = msg.replace("'\\r\\n'", "';'").replace("'\\n'", "';'") + ' (; вставлено в кінці рядка)'
        raise CompileError('CE-02', line, column + 1, msg)


def lexError(tok):
    """Повідомлення про лексичну помилку за типом токена-помилки (CE-01)."""
    text = tok.text
    if tok.type == KrokLexer.ERR_STRING:
        i = 1
        while i < len(text):
            if text[i] == '\\':
                if text[i + 1:i + 2] not in ('n', 't', 'r', '"', '\\'):
                    return CompileError('CE-01', tok.line, tok.column + 1 + i,
                                        'невідома escape-послідовність {0}'.format(text[i:i + 2]))
                i += 2
            else:
                i += 1
        return CompileError('CE-01', tok.line, tok.column + 1, 'незакритий рядковий літерал {0}'.format(text))
    return CompileError('CE-01', tok.line, tok.column + 1, LEX_ERRORS[tok.type].format(repr(text)))


def tokenize(text):
    """Лексичний аналіз: потік токенів (CommonTokenStream); лексична помилка - CompileError CE-01."""
    lexer = KrokLexer(InputStream(text))
    lexer.removeErrorListeners()
    lexer.addErrorListener(SyntaxErrorListener())
    stream = CommonTokenStream(lexer)
    stream.fill()
    for tok in stream.tokens:
        if tok.type in LEX_ERRORS or tok.type == KrokLexer.ERR_STRING:
            raise lexError(tok)
    return stream


def parse(stream):
    """Синтаксичний аналіз згенерованим KrokParser: дерево розбору або CompileError CE-02."""
    parser = KrokParser(stream)
    parser.removeErrorListeners()
    parser.addErrorListener(SyntaxErrorListener())
    return parser, parser.program()


def translate(text):
    """Лексичний, синтаксичний і семантичний аналіз: (parser, дерево, семантичний аналізатор)."""
    stream = tokenize(text)
    parser, tree = parse(stream)
    return parser, tree, Semantic().analyze(tree)


def execute(tree, sem, stdin=None, stdout=None):
    """Виконання програми в окремому потоці з великим стеком (глибока рекурсія мовою Krok).
    Повертає None або KrokRuntimeError."""
    result = []

    def target():
        try:
            Interpreter(sem, stdin, stdout).visitProgram(tree)
            result.append(None)
        except KrokRuntimeError as e:
            result.append(e)

    old = sys.getrecursionlimit()
    sys.setrecursionlimit(max(old, 20 * MAX_DEPTH))
    size = threading.stack_size(255 * 1024 * 1024)     # менше межі 256 МБ для потоку Windows
    try:
        t = threading.Thread(target=target)
        t.start()
        t.join()
    finally:
        threading.stack_size(size)
        sys.setrecursionlimit(old)
    return result[0] if result else None


def showToken(tok):
    """Токен у форматі TestRig (grun -tokens): [@номер,початок:кінець='текст',<тип>,рядок:стовпчик]."""
    name = KrokLexer.literalNames[tok.type] if 0 < tok.type < len(KrokLexer.literalNames) \
        and KrokLexer.literalNames[tok.type] != '<INVALID>' else \
        KrokLexer.symbolicNames[tok.type] if tok.type > 0 else 'EOF'
    text = tok.text.replace('\r', '\\r').replace('\n', '\\n').replace('\t', '\\t')
    return "[@{0},{1}:{2}='{3}',<{4}>,{5}:{6}]".format(tok.tokenIndex, tok.start, tok.stop, text, name,
                                                       tok.line, tok.column)


def main(argv):
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', newline='\n')
        sys.stderr.reconfigure(encoding='utf-8', newline='\n')
        sys.stdin.reconfigure(encoding='utf-8')
    opts = {a for a in argv[1:] if a.startswith('--')}
    files = [a for a in argv[1:] if not a.startswith('--')]
    if len(files) != 1:
        print(__doc__)
        return 1
    with open(files[0], encoding='utf-8-sig', newline='') as f:       # CRLF без перетворення (як у grun)
        text = f.read()
    try:
        stream = tokenize(text)
        if '--tokens' in opts:
            for tok in stream.tokens:
                print(showToken(tok))
        parser, tree = parse(stream)
        if '--tree' in opts:
            print(tree.toStringTree(recog=parser))
        sem = Semantic().analyze(tree)
    except CompileError as e:
        print(e, file=sys.stderr)
        return 1
    if '--table' in opts:
        sem.printTabNames()
    if '--check' in opts:
        for line, col, message in sem.warnings:
            print('warning at {0}:{1}: {2}'.format(line, col, message), file=sys.stderr)
        print('Аналіз завершено успішно: помилок немає, попереджень: {0}'.format(len(sem.warnings)))
        return 0
    err = execute(tree, sem)
    sys.stdout.flush()
    if err is not None:
        print(err, file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
