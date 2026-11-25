// Referenced Assemblies
.assembly extern mscorlib
{
  .publickeytoken = (B7 7A 5C 56 19 34 E0 89 )
  .ver 4:0:0:0
}

.assembly extern System
{
  .publickeytoken = (B7 7A 5C 56 19 34 E0 89 )
  .ver 4:0:0:0
}

.assembly extern System.Numerics
{
  .publickeytoken = (B7 7A 5C 56 19 34 E0 89 )
  .ver 4:0:0:0
}

// Our assembly
.assembly '02_if_else'
{
  .hash algorithm 0x00008004
  .ver 0:0:0:0
}

.module '02_if_else.exe'
.stackreserve 0x04000000       // стек основного потоку: глибока рекурсія, RE-06

.class private auto ansi beforefieldinit Program
       extends [mscorlib]System.Object
{
  .method private hidebysig static void  Main() cil managed
  {
    .entrypoint
    .maxstack  3
    .locals ()
    call       class [mscorlib]System.Globalization.CultureInfo [mscorlib]System.Globalization.CultureInfo::get_InvariantCulture()
    call       void [mscorlib]System.Globalization.CultureInfo::set_CurrentCulture(class [mscorlib]System.Globalization.CultureInfo)
    ldc.i4.0
    newobj     instance void [mscorlib]System.Text.UTF8Encoding::.ctor(bool)
    call       void [mscorlib]System.Console::set_OutputEncoding(class [mscorlib]System.Text.Encoding)
    ldc.i4.0
    newobj     instance void [mscorlib]System.Text.UTF8Encoding::.ctor(bool)
    call       void [mscorlib]System.Console::set_InputEncoding(class [mscorlib]System.Text.Encoding)
    call       class [mscorlib]System.IO.TextWriter [mscorlib]System.Console::get_Out()
    ldstr      "\n"
    callvirt   instance void [mscorlib]System.IO.TextWriter::set_NewLine(string)
    call       class [mscorlib]System.IO.TextWriter [mscorlib]System.Console::get_Error()
    ldstr      "\n"
    callvirt   instance void [mscorlib]System.IO.TextWriter::set_NewLine(string)
    .try
    {
      ldstr      "RE-06 at 6:6: stack overflow"
      stsfld     string Program::'$at'
      call       void Program::'<Main>main'()
      leave      m1
    }
    catch [mscorlib]System.ArithmeticException
    {
      pop
      ldsfld     string Program::'$at'
      call       void Program::'$fail'(string)
      leave      m1
    }
    catch [mscorlib]System.InsufficientExecutionStackException
    {
      pop
      ldsfld     string Program::'$at'
      call       void Program::'$fail'(string)
      leave      m1
    }
m1:
    ret
  } // end of method Program::Main

  .field static string '$at'          // позиція операції, що може завершитися помилкою

  .method assembly hidebysig static void 
          '<Main>main'() cil managed
  {
     .maxstack  2
    .locals (
       [0]  float64 t
     )
    call       void [mscorlib]System.Runtime.CompilerServices.RuntimeHelpers::EnsureSufficientExecutionStack()
    ldloca     t
    ldc.r8     0.0
    stind.r8
    ldloca     t
    ldstr      "8:11"
    call       float64 Program::'$scanFloat'(string)
    stind.r8
    ldloc      t
    ldc.r8     0.0
    clt
    brfalse    m1
    ldstr      "мороз"
    call       void [mscorlib]System.Console::WriteLine(string)
    br         m2
m1:
    ldloc      t
    ldc.r8     15.0
    clt
    brfalse    m3
    ldstr      "прохолодно"
    call       void [mscorlib]System.Console::WriteLine(string)
    br         m4
m3:
    ldloc      t
    ldc.r8     25.0
    cgt
    ldc.i4.0
    ceq
    brfalse    m5
    ldloc      t
    ldc.r8     20.0
    ceq
    ldc.i4.0
    ceq
    br         m6
m5:
    ldc.i4.0
m6:
    brfalse    m7
    ldstr      "комфортно"
    call       void [mscorlib]System.Console::WriteLine(string)
    br         m8
m7:
    ldstr      "спекотно або рівно 20"
    call       void [mscorlib]System.Console::WriteLine(string)
m8:
m4:
m2:
    ret
    
  } // end of method Program::'<Main>main'

  .method assembly hidebysig static void '$badInput'(string a, string b, string c) cil managed
  {
    .maxstack 8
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
    ldstr ": cannot convert \""
    stelem.ref
    dup
    ldc.i4.3
    ldarg a
    stelem.ref
    dup
    ldc.i4.4
    ldstr "\" to "
    stelem.ref
    dup
    ldc.i4.5
    ldarg b
    stelem.ref
    call string [mscorlib]System.String::Concat(string[])
    call void Program::'$fail'(string)
    ret
  } // end of method Program::'$badInput'

  .method assembly hidebysig static void '$fail'(string a) cil managed
  {
    .maxstack 8
    call class [mscorlib]System.IO.TextWriter [mscorlib]System.Console::get_Out()
    callvirt instance void [mscorlib]System.IO.TextWriter::Flush()
    call class [mscorlib]System.IO.TextWriter [mscorlib]System.Console::get_Error()
    ldstr "runtime error "
    ldarg a
    call string [mscorlib]System.String::Concat(string, string)
    callvirt instance void [mscorlib]System.IO.TextWriter::WriteLine(string)
    ldc.i4.2
    call void [mscorlib]System.Environment::Exit(int32)
    ret
  } // end of method Program::'$fail'

  .method assembly hidebysig static int32 '$fits'(int64 a, int32 b, bool c, valuetype [System.Numerics]System.Numerics.BigInteger d, int32 e) cil managed
  {
    .maxstack 8
    .locals init (int32 A, int32 B, valuetype [System.Numerics]System.Numerics.BigInteger X, valuetype [System.Numerics]System.Numerics.BigInteger C, valuetype [System.Numerics]System.Numerics.BigInteger H, valuetype [System.Numerics]System.Numerics.BigInteger L, int32 ch, int32 cl)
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
    call valuetype [System.Numerics]System.Numerics.BigInteger [System.Numerics]System.Numerics.BigInteger::op_Implicit(int64)
    ldarg b
    ldloc A
    add
    ldloc B
    call valuetype [System.Numerics]System.Numerics.BigInteger Program::'$scale'(valuetype [System.Numerics]System.Numerics.BigInteger, int32, int32)
    stloc X
    ldarg d
    ldloc A
    ldarg e
    ldloc B
    add
    call valuetype [System.Numerics]System.Numerics.BigInteger Program::'$scale'(valuetype [System.Numerics]System.Numerics.BigInteger, int32, int32)
    stloc C
    ldc.i4.1
    call valuetype [System.Numerics]System.Numerics.BigInteger [System.Numerics]System.Numerics.BigInteger::op_Implicit(int32)
    ldarg b
    ldc.i4.1
    sub
    ldloc A
    add
    ldloc B
    call valuetype [System.Numerics]System.Numerics.BigInteger Program::'$scale'(valuetype [System.Numerics]System.Numerics.BigInteger, int32, int32)
    dup
    stloc H
    stloc L
    ldarg c
    brfalse SYMMETRIC
    ldc.i4.1
    call valuetype [System.Numerics]System.Numerics.BigInteger [System.Numerics]System.Numerics.BigInteger::op_Implicit(int32)
    ldarg b
    ldc.i4.2
    sub
    ldloc A
    add
    ldloc B
    call valuetype [System.Numerics]System.Numerics.BigInteger Program::'$scale'(valuetype [System.Numerics]System.Numerics.BigInteger, int32, int32)
    stloc L
SYMMETRIC:
    ldloc C
    ldloc X
    ldloc H
    call valuetype [System.Numerics]System.Numerics.BigInteger [System.Numerics]System.Numerics.BigInteger::op_Addition(valuetype [System.Numerics]System.Numerics.BigInteger, valuetype [System.Numerics]System.Numerics.BigInteger)
    call int32 [System.Numerics]System.Numerics.BigInteger::Compare(valuetype [System.Numerics]System.Numerics.BigInteger, valuetype [System.Numerics]System.Numerics.BigInteger)
    stloc ch
    ldloc C
    ldloc X
    ldloc L
    call valuetype [System.Numerics]System.Numerics.BigInteger [System.Numerics]System.Numerics.BigInteger::op_Subtraction(valuetype [System.Numerics]System.Numerics.BigInteger, valuetype [System.Numerics]System.Numerics.BigInteger)
    call int32 [System.Numerics]System.Numerics.BigInteger::Compare(valuetype [System.Numerics]System.Numerics.BigInteger, valuetype [System.Numerics]System.Numerics.BigInteger)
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
    ret
  } // end of method Program::'$fits'

  .method assembly hidebysig static string '$input'(string a) cil managed
  {
    .maxstack 8
    call string Program::'$word'()
    dup
    brtrue OK
    pop
    ldstr "RE-08 at "
    ldarg a
    ldstr ": unexpected end of input"
    call string [mscorlib]System.String::Concat(string, string, string)
    call void Program::'$fail'(string)
    ldnull
OK:
    ret
  } // end of method Program::'$input'

  .method assembly hidebysig static int32 '$near'(float64 a, valuetype [System.Numerics]System.Numerics.BigInteger b, int32 c) cil managed
  {
    .maxstack 8
    .locals init (int32 be, int64 m, bool bnd, int32 e2)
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
    call int32 Program::'$fits'(int64, int32, bool, valuetype [System.Numerics]System.Numerics.BigInteger, int32)
    ret
  } // end of method Program::'$near'

  .method assembly hidebysig static valuetype [System.Numerics]System.Numerics.BigInteger '$scale'(valuetype [System.Numerics]System.Numerics.BigInteger a, int32 b, int32 c) cil managed
  {
    .maxstack 8
    ldarg a
    ldarg b
    call valuetype [System.Numerics]System.Numerics.BigInteger [System.Numerics]System.Numerics.BigInteger::op_LeftShift(valuetype [System.Numerics]System.Numerics.BigInteger, int32)
    ldc.i4.s 10
    call valuetype [System.Numerics]System.Numerics.BigInteger [System.Numerics]System.Numerics.BigInteger::op_Implicit(int32)
    ldarg c
    call valuetype [System.Numerics]System.Numerics.BigInteger [System.Numerics]System.Numerics.BigInteger::Pow(valuetype [System.Numerics]System.Numerics.BigInteger, int32)
    call valuetype [System.Numerics]System.Numerics.BigInteger [System.Numerics]System.Numerics.BigInteger::op_Multiply(valuetype [System.Numerics]System.Numerics.BigInteger, valuetype [System.Numerics]System.Numerics.BigInteger)
    ret
  } // end of method Program::'$scale'

  .method assembly hidebysig static float64 '$scanFloat'(string a) cil managed
  {
    .maxstack 8
    .locals init (string w, float64 v, string s, int32 k, int32 ex, string mant, string digits, int32 t, valuetype [System.Numerics]System.Numerics.BigInteger D, bool minus, int32 i)
    ldarg a
    call string Program::'$input'(string)
    stloc w
    ldloc w
    ldstr "^[+-]?([0-9]+[.]?[0-9]*|[.][0-9]+)([eE][+-]?[0-9]+)?$"
    call bool [System]System.Text.RegularExpressions.Regex::IsMatch(string, string)
    brfalse BAD
    ldloc w
    ldc.i4 167
    call class [mscorlib]System.Globalization.CultureInfo [mscorlib]System.Globalization.CultureInfo::get_InvariantCulture()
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
    call class [mscorlib]System.Globalization.CultureInfo [mscorlib]System.Globalization.CultureInfo::get_InvariantCulture()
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
    call valuetype [System.Numerics]System.Numerics.BigInteger [System.Numerics]System.Numerics.BigInteger::Parse(string)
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
    call int32 Program::'$near'(float64, valuetype [System.Numerics]System.Numerics.BigInteger, int32)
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
    ret
  } // end of method Program::'$scanFloat'

  .method assembly hidebysig static bool '$space'(int32 a) cil managed
  {
    .maxstack 8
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
    ret
  } // end of method Program::'$space'

  .method assembly hidebysig static string '$word'() cil managed
  {
    .maxstack 8
    .locals init (int32 c, class [mscorlib]System.Text.StringBuilder sb)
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
    ret
  } // end of method Program::'$word' 

} // end of class Program


