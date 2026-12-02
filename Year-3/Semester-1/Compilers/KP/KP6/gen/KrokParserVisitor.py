# Generated from KrokParser.g4 by ANTLR 4.13.2
from antlr4 import *
if "." in __name__:
    from .KrokParser import KrokParser
else:
    from KrokParser import KrokParser

# This class defines a complete generic visitor for a parse tree produced by KrokParser.

class KrokParserVisitor(ParseTreeVisitor):

    # Visit a parse tree produced by KrokParser#program.
    def visitProgram(self, ctx:KrokParser.ProgramContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by KrokParser#eos.
    def visitEos(self, ctx:KrokParser.EosContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by KrokParser#packageClause.
    def visitPackageClause(self, ctx:KrokParser.PackageClauseContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by KrokParser#importDecl.
    def visitImportDecl(self, ctx:KrokParser.ImportDeclContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by KrokParser#topLevelDecl.
    def visitTopLevelDecl(self, ctx:KrokParser.TopLevelDeclContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by KrokParser#varDecl.
    def visitVarDecl(self, ctx:KrokParser.VarDeclContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by KrokParser#constDecl.
    def visitConstDecl(self, ctx:KrokParser.ConstDeclContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by KrokParser#typeDecl.
    def visitTypeDecl(self, ctx:KrokParser.TypeDeclContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by KrokParser#structType.
    def visitStructType(self, ctx:KrokParser.StructTypeContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by KrokParser#fieldList.
    def visitFieldList(self, ctx:KrokParser.FieldListContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by KrokParser#fieldDecl.
    def visitFieldDecl(self, ctx:KrokParser.FieldDeclContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by KrokParser#identList.
    def visitIdentList(self, ctx:KrokParser.IdentListContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by KrokParser#type.
    def visitType(self, ctx:KrokParser.TypeContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by KrokParser#basicType.
    def visitBasicType(self, ctx:KrokParser.BasicTypeContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by KrokParser#typeName.
    def visitTypeName(self, ctx:KrokParser.TypeNameContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by KrokParser#arrayType.
    def visitArrayType(self, ctx:KrokParser.ArrayTypeContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by KrokParser#funcDecl.
    def visitFuncDecl(self, ctx:KrokParser.FuncDeclContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by KrokParser#paramList.
    def visitParamList(self, ctx:KrokParser.ParamListContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by KrokParser#paramGroup.
    def visitParamGroup(self, ctx:KrokParser.ParamGroupContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by KrokParser#paramType.
    def visitParamType(self, ctx:KrokParser.ParamTypeContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by KrokParser#block.
    def visitBlock(self, ctx:KrokParser.BlockContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by KrokParser#statementList.
    def visitStatementList(self, ctx:KrokParser.StatementListContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by KrokParser#statement.
    def visitStatement(self, ctx:KrokParser.StatementContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by KrokParser#simpleStmt.
    def visitSimpleStmt(self, ctx:KrokParser.SimpleStmtContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by KrokParser#assignOp.
    def visitAssignOp(self, ctx:KrokParser.AssignOpContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by KrokParser#incDecOp.
    def visitIncDecOp(self, ctx:KrokParser.IncDecOpContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by KrokParser#ifStmt.
    def visitIfStmt(self, ctx:KrokParser.IfStmtContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by KrokParser#forStmt.
    def visitForStmt(self, ctx:KrokParser.ForStmtContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by KrokParser#forHeader.
    def visitForHeader(self, ctx:KrokParser.ForHeaderContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by KrokParser#returnStmt.
    def visitReturnStmt(self, ctx:KrokParser.ReturnStmtContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by KrokParser#ioStmt.
    def visitIoStmt(self, ctx:KrokParser.IoStmtContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by KrokParser#outputCall.
    def visitOutputCall(self, ctx:KrokParser.OutputCallContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by KrokParser#inputCall.
    def visitInputCall(self, ctx:KrokParser.InputCallContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by KrokParser#expressionList.
    def visitExpressionList(self, ctx:KrokParser.ExpressionListContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by KrokParser#expression.
    def visitExpression(self, ctx:KrokParser.ExpressionContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by KrokParser#orExpr.
    def visitOrExpr(self, ctx:KrokParser.OrExprContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by KrokParser#andExpr.
    def visitAndExpr(self, ctx:KrokParser.AndExprContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by KrokParser#relExpr.
    def visitRelExpr(self, ctx:KrokParser.RelExprContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by KrokParser#addExpr.
    def visitAddExpr(self, ctx:KrokParser.AddExprContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by KrokParser#mulExpr.
    def visitMulExpr(self, ctx:KrokParser.MulExprContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by KrokParser#unaryExpr.
    def visitUnaryExpr(self, ctx:KrokParser.UnaryExprContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by KrokParser#powerExpr.
    def visitPowerExpr(self, ctx:KrokParser.PowerExprContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by KrokParser#primaryExpr.
    def visitPrimaryExpr(self, ctx:KrokParser.PrimaryExprContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by KrokParser#selector.
    def visitSelector(self, ctx:KrokParser.SelectorContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by KrokParser#index.
    def visitIndex(self, ctx:KrokParser.IndexContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by KrokParser#arguments.
    def visitArguments(self, ctx:KrokParser.ArgumentsContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by KrokParser#argumentList.
    def visitArgumentList(self, ctx:KrokParser.ArgumentListContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by KrokParser#argument.
    def visitArgument(self, ctx:KrokParser.ArgumentContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by KrokParser#addrExpr.
    def visitAddrExpr(self, ctx:KrokParser.AddrExprContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by KrokParser#operand.
    def visitOperand(self, ctx:KrokParser.OperandContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by KrokParser#dereference.
    def visitDereference(self, ctx:KrokParser.DereferenceContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by KrokParser#conversion.
    def visitConversion(self, ctx:KrokParser.ConversionContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by KrokParser#lenCall.
    def visitLenCall(self, ctx:KrokParser.LenCallContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by KrokParser#arrayLit.
    def visitArrayLit(self, ctx:KrokParser.ArrayLitContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by KrokParser#literalValue.
    def visitLiteralValue(self, ctx:KrokParser.LiteralValueContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by KrokParser#element.
    def visitElement(self, ctx:KrokParser.ElementContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by KrokParser#literal.
    def visitLiteral(self, ctx:KrokParser.LiteralContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by KrokParser#boolLit.
    def visitBoolLit(self, ctx:KrokParser.BoolLitContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by KrokParser#relOp.
    def visitRelOp(self, ctx:KrokParser.RelOpContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by KrokParser#addOp.
    def visitAddOp(self, ctx:KrokParser.AddOpContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by KrokParser#mulOp.
    def visitMulOp(self, ctx:KrokParser.MulOpContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by KrokParser#unaryOp.
    def visitUnaryOp(self, ctx:KrokParser.UnaryOpContext):
        return self.visitChildren(ctx)



del KrokParser