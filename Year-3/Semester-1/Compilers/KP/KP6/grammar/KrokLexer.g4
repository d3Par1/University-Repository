// Лексична граматика мови Krok у нотації ANTLR4
// (специфікація мови Krok, розд. «Лексична структура»; РБНФ - RGR/RGR1/grammar/krok.ebnf).
// Окрема граматика лексера (lexer grammar), бо режими лексера (mode) дозволені лише в ній:
// режим NLSEMI реалізує автоматичну вставку крапки з комою без коду цільовою мовою,
// тому та сама граматика працює з будь-якою ціллю ANTLR4 (Java для TestRig, Python 3).
lexer grammar KrokLexer;

// ---------------------------------------------------------------- ключові слова (Keyword)
PACKAGE : 'package' ;
IMPORT  : 'import' ;
FUNC    : 'func' ;
VAR     : 'var' ;
CONST   : 'const' ;
TYPE    : 'type' ;
STRUCT  : 'struct' ;
IF      : 'if' ;
ELSE    : 'else' ;
FOR     : 'for' ;
RETURN  : 'return' -> mode(NLSEMI) ;
INT     : 'int'    -> mode(NLSEMI) ;
FLOAT   : 'float'  -> mode(NLSEMI) ;
BOOL    : 'bool'   -> mode(NLSEMI) ;
STRING  : 'string' -> mode(NLSEMI) ;
LEN     : 'len' ;
FMT     : 'fmt' ;
PRINT   : 'Print' ;
PRINTLN : 'Println' ;
SCAN    : 'Scan' ;

// логічні літерали (BoolLit)
TRUE    : 'true'  -> mode(NLSEMI) ;
FALSE   : 'false' -> mode(NLSEMI) ;

// ---------------------------------------------------------------- оператори (Operator)
POW     : '**' ;
EQ      : '==' ;
NE      : '!=' ;
LE      : '<=' ;
GE      : '>=' ;
AND     : '&&' ;
OR      : '||' ;
DEFINE  : ':=' ;
INC     : '++' -> mode(NLSEMI) ;
DEC     : '--' -> mode(NLSEMI) ;
LT      : '<' ;
GT      : '>' ;
PLUS    : '+' ;
MINUS   : '-' ;
STAR    : '*' ;
SLASH   : '/' ;
PERCENT : '%' ;
NOT     : '!' ;
ASSIGN  : '=' ;
AMP     : '&' ;

// ---------------------------------------------------------------- роздільники (Delimiter)
LPAREN  : '(' ;
RPAREN  : ')' -> mode(NLSEMI) ;
LBRACK  : '[' ;
RBRACK  : ']' -> mode(NLSEMI) ;
LBRACE  : '{' ;
RBRACE  : '}' -> mode(NLSEMI) ;
COMMA   : ',' ;
SEMI    : ';' ;
DOT     : '.' ;

// ---------------------------------------------------------------- ідентифікатори та літерали
IDENT      : LETTER ( LETTER | DIGIT )* -> mode(NLSEMI) ;
INT_LIT    : ( '0' | [1-9] DIGIT* ) -> mode(NLSEMI) ;
FLOAT_LIT  : ( DIGITS '.' DIGITS? EXPONENT?
             | DIGITS EXPONENT
             | '.' DIGITS EXPONENT? ) -> mode(NLSEMI) ;
STRING_LIT : '"' ( ~["\\\r\n] | ESCAPE_SEQ )* '"' -> mode(NLSEMI) ;

fragment LETTER     : [a-zA-Z_] ;
fragment DIGIT      : [0-9] ;
fragment DIGITS     : DIGIT+ ;
fragment EXPONENT   : [eE] [+-]? DIGITS ;
fragment ESCAPE_SEQ : '\\' [ntr"\\] ;

// ---------------------------------------------------------------- лексеми, що не є токенами
WS      : [ \t]+ -> skip ;                 // пробільні символи (WhiteSpace)
EOL     : '\r'? '\n' -> skip ;             // кінець рядка (EndOfLine) без вставки ';'
COMMENT : '//' ~[\r\n]* -> skip ;          // коментар до кінця рядка (Comment)

// ---------------------------------------------------------------- лексичні помилки (CE-01)
// Окремі типи токенів: прикладна програма за типом формує точне повідомлення.
// Правило найдовшого збігу робить їх «пастками»: коректна лексема завжди не коротша.
ERR_LEADING_ZERO  : '0' DIGIT+ ;                                         // 007
ERR_EXPONENT      : ( DIGITS ( '.' DIGITS? )? | '.' DIGITS ) [eE] [+-]? ;   // 1e+, 2.5e
ERR_NUMBER_LETTER : ( DIGITS ( '.' DIGITS? )? EXPONENT? | '.' DIGITS EXPONENT? )
                    LETTER ( LETTER | DIGIT )* ;                         // 12abc
ERR_STRING        : '"' ( ~["\\\r\n] | '\\' ~[\r\n] )* '"'? ;            // "abc  або "a\q"
ERR_CHAR          : . ;                                                  // @  :  |  кирилиця поза рядком

// ---------------------------------------------------------------- автоматична вставка ';'
// Режим NLSEMI вмикається після ідентифікатора, літерала, return, int, float, bool, string, ++, --, ), ], }.
// Кінець рядка в цьому режимі дає токен SEMI; коментар діє як пробіл і правила не змінює;
// будь-який інший символ повертає лексер у звичайний режим без вставки.
// Кінець файлу: лексер ANTLR4 після останнього токена одразу видає EOF (прапорець _hitEOF середовища
// виконання), тож правило лексера з EOF не спрацювало б; ';' перед кінцем файлу замінює EOF у правилі eos.
mode NLSEMI;
NLSEMI_WS      : [ \t]+ -> skip ;
NLSEMI_COMMENT : '//' ~[\r\n]* -> skip ;
NLSEMI_EOL     : '\r'? '\n' -> type(SEMI), mode(DEFAULT_MODE) ;
NLSEMI_SEMI    : ';' -> type(SEMI), mode(DEFAULT_MODE) ;
NLSEMI_OTHER   : -> skip, mode(DEFAULT_MODE) ;
