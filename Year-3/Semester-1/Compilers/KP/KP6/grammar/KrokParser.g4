// Синтаксична граматика мови Krok у нотації ANTLR4
// (специфікація мови Krok, розд. «Повна граматика мови»; РБНФ - RGR/RGR1/grammar/krok.ebnf).
// Правила відповідають правилам РБНФ один до одного (імена - lowerCamelCase); замість праворекурсивних
// FieldTail, StatementTail, ElementTail - замикання ( )*: ALL(*)-аналізатор ANTLR4 не потребує LL(1)-факторизації,
// а мова та сама: [ X Tail ], Tail = [ ';' [ X Tail ] ]  ==  ( X ( ';' X )* ';'? )?
parser grammar KrokParser;

options { tokenVocab = KrokLexer; }

// ---------------------------------------------------------------- § Структура програми
program        : packageClause eos ( importDecl eos )* ( topLevelDecl eos )* EOF ;
eos            : SEMI | EOF ;                    // ';' (явна чи вставлена) або кінець файлу замість вставленої ';'
packageClause  : PACKAGE IDENT ;
importDecl     : IMPORT STRING_LIT ;
topLevelDecl   : varDecl | constDecl | typeDecl | funcDecl ;

// ---------------------------------------------------------------- § Оголошення
varDecl        : VAR identList ( type ( ASSIGN expressionList )? | ASSIGN expressionList ) ;
constDecl      : CONST IDENT type? ASSIGN expression ;
typeDecl       : TYPE IDENT ( type | structType ) ;
structType     : STRUCT LBRACE fieldList RBRACE ;
fieldList      : ( fieldDecl ( SEMI fieldDecl )* SEMI? )? ;          // FieldList, FieldTail
fieldDecl      : identList type ;
identList      : IDENT ( COMMA IDENT )* ;

// ---------------------------------------------------------------- § Типи
type           : basicType | typeName | arrayType ;
basicType      : INT | FLOAT | BOOL | STRING ;
typeName       : IDENT ;
arrayType      : LBRACK expression RBRACK type ;

// ---------------------------------------------------------------- § Функції
funcDecl       : FUNC IDENT LPAREN paramList? RPAREN type? block ;
paramList      : paramGroup ( COMMA paramGroup )* ;
paramGroup     : identList paramType ;
paramType      : STAR? type ;

// ---------------------------------------------------------------- § Інструкції
block          : LBRACE statementList RBRACE ;
statementList  : ( statement ( SEMI statement )* SEMI? )? ;          // StatementList, StatementTail
statement      : varDecl | constDecl | ifStmt | forStmt | returnStmt
               | ioStmt | block | simpleStmt ;
simpleStmt     : expression ( assignOp expression | incDecOp )? ;
assignOp       : ASSIGN | DEFINE ;
incDecOp       : INC | DEC ;
ifStmt         : IF expression block ( ELSE ( ifStmt | block ) )? ;
forStmt        : FOR forHeader block ;
forHeader      : simpleStmt ( SEMI expression SEMI simpleStmt )? ;
returnStmt     : RETURN expression? ;
ioStmt         : FMT DOT ( outputCall | inputCall ) ;
outputCall     : ( PRINT | PRINTLN ) LPAREN expressionList? RPAREN ;
inputCall      : SCAN LPAREN addrExpr ( COMMA addrExpr )* RPAREN ;

// ---------------------------------------------------------------- § Вирази
expressionList : expression ( COMMA expression )* ;
expression     : orExpr ;
orExpr         : andExpr ( OR andExpr )* ;
andExpr        : relExpr ( AND relExpr )* ;
relExpr        : addExpr ( relOp addExpr )? ;                         // порівняння неасоціативні
addExpr        : mulExpr ( addOp mulExpr )* ;
mulExpr        : unaryExpr ( mulOp unaryExpr )* ;
unaryExpr      : unaryOp unaryExpr | powerExpr ;
powerExpr      : primaryExpr ( POW unaryExpr )? ;                     // ** правоасоціативний
primaryExpr    : operand ( selector | index | arguments )* ;
selector       : DOT IDENT ;
index          : LBRACK expression RBRACK ;
arguments      : LPAREN argumentList? RPAREN ;
argumentList   : argument ( COMMA argument )* ;
argument       : addrExpr | expression ;
addrExpr       : AMP primaryExpr ;
operand        : literal | IDENT | dereference | conversion | lenCall | arrayLit
               | LPAREN expression RPAREN ;
dereference    : STAR IDENT ;
conversion     : basicType LPAREN expression RPAREN ;
lenCall        : LEN LPAREN expression RPAREN ;
arrayLit       : arrayType literalValue ;
literalValue   : LBRACE ( element ( COMMA element )* COMMA? )? RBRACE ;  // LiteralValue, ElementTail
element        : expression | literalValue ;
literal        : INT_LIT | FLOAT_LIT | STRING_LIT | boolLit ;
boolLit        : TRUE | FALSE ;
relOp          : EQ | NE | LT | LE | GT | GE ;
addOp          : PLUS | MINUS ;
mulOp          : STAR | SLASH | PERCENT ;
unaryOp        : MINUS | PLUS | NOT ;
