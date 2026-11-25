// Referenced Assemblies
.assembly extern mscorlib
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
.assembly '06_arrays_structs'
{
  .hash algorithm 0x00008004
  .ver 0:0:0:0
}

.module '06_arrays_structs.exe'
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
    call       class [mscorlib]System.IO.TextWriter [mscorlib]System.Console::get_Out()
    ldstr      "\n"
    callvirt   instance void [mscorlib]System.IO.TextWriter::set_NewLine(string)
    call       class [mscorlib]System.IO.TextWriter [mscorlib]System.Console::get_Error()
    ldstr      "\n"
    callvirt   instance void [mscorlib]System.IO.TextWriter::set_NewLine(string)
    .try
    {
      ldstr      "RE-06 at 21:6: stack overflow"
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

  .class nested assembly sequential ansi sealed beforefieldinit Vec
         extends [mscorlib]System.ValueType
  {
    .field public float64 x
    .field public float64 y
  } // end of struct Vec

  .class nested assembly sequential ansi sealed beforefieldinit Segment
         extends [mscorlib]System.ValueType
  {
    .field public valuetype Program/Vec from
    .field public valuetype Program/Vec 'to'
    .field public string name
  } // end of struct Segment

  .method assembly hidebysig static int64[][] '$zero_[2][2]int'() cil managed
  {
    .maxstack 8
    .locals init (int64[][] r, int32 i)
    ldc.i4 2
    newarr int64[]
    stloc r
    ldc.i4.0
    stloc i
    br COND
LOOP:
    ldloc r
    ldloc i
    ldc.i4 2
    newarr int64
    stelem.ref
    ldloc i
    ldc.i4.1
    add
    stloc i
COND:
    ldloc i
    ldc.i4 2
    blt LOOP
    ldloc r
    ret
  } // end of method Program::'$zero_[2][2]int'

  .method assembly hidebysig static valuetype Program/Segment '$zero_Segment'() cil managed
  {
    .maxstack 8
    .locals init (valuetype Program/Segment r)
    ldloca r
    ldstr ""
    stfld string Program/Segment::name
    ldloc r
    ret
  } // end of method Program::'$zero_Segment'

  .field static string '$at'          // позиція операції, що може завершитися помилкою

  .method assembly hidebysig static float64 
          '<Main>length'(valuetype Program/Segment s) cil managed
  {
     .maxstack  4
    .locals (
       [0]  float64 dx,
       [1]  float64 dy
     )
    call       void [mscorlib]System.Runtime.CompilerServices.RuntimeHelpers::EnsureSufficientExecutionStack()
    ldloca     dx
    ldarga     s
    ldflda     valuetype Program/Vec Program/Segment::'to'
    ldfld      float64 Program/Vec::x
    ldarga     s
    ldflda     valuetype Program/Vec Program/Segment::from
    ldfld      float64 Program/Vec::x
    ldstr      "RE-03 at 16:15: float overflow"
    stsfld     string Program::'$at'
    sub
    ckfinite
    stind.r8
    ldloca     dy
    ldarga     s
    ldflda     valuetype Program/Vec Program/Segment::'to'
    ldfld      float64 Program/Vec::y
    ldarga     s
    ldflda     valuetype Program/Vec Program/Segment::from
    ldfld      float64 Program/Vec::y
    ldstr      "RE-03 at 17:15: float overflow"
    stsfld     string Program::'$at'
    sub
    ckfinite
    stind.r8
    ldloc      dx
    ldloc      dx
    ldstr      "RE-03 at 18:12: float overflow"
    stsfld     string Program::'$at'
    mul
    ckfinite
    ldloc      dy
    ldloc      dy
    ldstr      "RE-03 at 18:20: float overflow"
    stsfld     string Program::'$at'
    mul
    ckfinite
    ldstr      "RE-03 at 18:16: float overflow"
    stsfld     string Program::'$at'
    add
    ckfinite
    ldc.r8     0.5
    ldstr      "18:25"
    call       float64 Program::'$fpow'(float64, float64, string)
    ret
    
  } // end of method Program::'<Main>length'

  .method assembly hidebysig static void 
          '<Main>main'() cil managed
  {
     .maxstack  8
    .locals (
       [0]  int64[][] m,
       [1]  int64[] sq,
       [2]  int64 i,
       [3]  valuetype Program/Segment s,
       [4]  valuetype Program/Segment c
     )
    call       void [mscorlib]System.Runtime.CompilerServices.RuntimeHelpers::EnsureSufficientExecutionStack()
    ldloca     m
    call       int64[][] Program::'$zero_[2][2]int'()
    dup
    ldc.i4     0
    ldc.i4     2
    newarr     int64
    dup
    ldc.i4     0
    ldc.i8     1
    stelem.i8
    dup
    ldc.i4     1
    ldc.i8     2
    stelem.i8
    stelem.ref
    dup
    ldc.i4     1
    ldc.i4     2
    newarr     int64
    dup
    ldc.i4     0
    ldc.i8     3
    stelem.i8
    dup
    ldc.i4     1
    ldc.i8     4
    stelem.i8
    stelem.ref
    stind.ref
    ldloca     sq
    ldc.i4     5
    newarr     int64
    stind.ref
    ldloca     i
    ldc.i8     0
    stind.i8
m1:
    ldloc      i
    ldc.i8     5
    clt
    brfalse    m4
    br         m3
m2:
    ldloca     i
    dup
    ldind.i8
    ldc.i8     1
    ldstr      "RE-02 at 27:28: integer overflow"
    stsfld     string Program::'$at'
    add.ovf
    stind.i8
    br         m1
m3:
    ldloc      sq
    ldloc      i
    ldc.i4     5
    ldstr      "28:5"
    call       int32 Program::'$index'(int64, int32, string)
    ldelema    int64
    ldloc      i
    ldloc      i
    ldstr      "RE-02 at 28:13: integer overflow"
    stsfld     string Program::'$at'
    mul.ovf
    stind.i8
    br         m2
m4:
    ldloca     s
    call       valuetype Program/Segment Program::'$zero_Segment'()
    stobj      valuetype Program/Segment
    ldloca     s
    ldflda     string Program/Segment::name
    ldstr      "AB"
    stind.ref
    ldloca     s
    ldflda     valuetype Program/Vec Program/Segment::'to'
    ldflda     float64 Program/Vec::x
    ldc.r8     3.0
    stind.r8
    ldloca     s
    ldflda     valuetype Program/Vec Program/Segment::'to'
    ldflda     float64 Program/Vec::y
    ldc.r8     4.0
    stind.r8
    ldloca     c
    ldloc      s
    stobj      valuetype Program/Segment
    ldloca     c
    ldflda     string Program/Segment::name
    ldstr      "copy"
    stind.ref
    ldloc      m
    ldc.i4     1
    ldelem.ref
    ldc.i4     0
    ldelem.i8
    call       string [mscorlib]System.Convert::ToString(int64)
    ldstr      " "
    ldloc      sq
    ldc.i4     4
    ldelem.i8
    call       string [mscorlib]System.Convert::ToString(int64)
    call       string [mscorlib]System.String::Concat(string, string, string)
    ldstr      " "
    ldloc      s
    ldstr      "RE-06 at 38:30: stack overflow"
    stsfld     string Program::'$at'
    call       float64 Program::'<Main>length'(valuetype Program/Segment)
    call       string Program::'$float'(float64)
    call       string [mscorlib]System.String::Concat(string, string, string)
    ldstr      " "
    ldloca     s
    ldfld      string Program/Segment::name
    call       string [mscorlib]System.String::Concat(string, string, string)
    ldstr      " "
    ldloca     c
    ldfld      string Program/Segment::name
    call       string [mscorlib]System.String::Concat(string, string, string)
    call       void [mscorlib]System.Console::WriteLine(string)
    ret
    
  } // end of method Program::'<Main>main'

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

  .method assembly hidebysig static string '$float'(float64 a) cil managed
  {
    .maxstack 8
    .locals init (string s, int32 p, string sign, int32 k, int32 e, string d, int32 n, string k_s, int32 be, int64 m, bool bnd, int32 e2, int32 q, int32 r, int32 t, valuetype [System.Numerics]System.Numerics.BigInteger N, valuetype [System.Numerics]System.Numerics.BigInteger D, valuetype [System.Numerics]System.Numerics.BigInteger D2)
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
    call valuetype [System.Numerics]System.Numerics.BigInteger [System.Numerics]System.Numerics.BigInteger::op_Implicit(int64)
    ldloc e2
    ldc.i4.0
    blt NEGEXP2
    ldloc e2
    call valuetype [System.Numerics]System.Numerics.BigInteger [System.Numerics]System.Numerics.BigInteger::op_LeftShift(valuetype [System.Numerics]System.Numerics.BigInteger, int32)
    stloc N
    ldc.i4.0
    stloc q
    br DIGITS
NEGEXP2:
    ldc.i4.5
    call valuetype [System.Numerics]System.Numerics.BigInteger [System.Numerics]System.Numerics.BigInteger::op_Implicit(int32)
    ldc.i4.0
    ldloc e2
    sub
    call valuetype [System.Numerics]System.Numerics.BigInteger [System.Numerics]System.Numerics.BigInteger::Pow(valuetype [System.Numerics]System.Numerics.BigInteger, int32)
    call valuetype [System.Numerics]System.Numerics.BigInteger [System.Numerics]System.Numerics.BigInteger::op_Multiply(valuetype [System.Numerics]System.Numerics.BigInteger, valuetype [System.Numerics]System.Numerics.BigInteger)
    stloc N
    ldloc e2
    stloc q
DIGITS:
    ldloca N
    call instance string [System.Numerics]System.Numerics.BigInteger::ToString()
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
    call valuetype [System.Numerics]System.Numerics.BigInteger [System.Numerics]System.Numerics.BigInteger::Parse(string)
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
    call instance bool [System.Numerics]System.Numerics.BigInteger::get_IsEven()
    brtrue CHECK
UP:
    ldloc D
    ldc.i4.1
    call valuetype [System.Numerics]System.Numerics.BigInteger [System.Numerics]System.Numerics.BigInteger::op_Implicit(int32)
    call valuetype [System.Numerics]System.Numerics.BigInteger [System.Numerics]System.Numerics.BigInteger::op_Addition(valuetype [System.Numerics]System.Numerics.BigInteger, valuetype [System.Numerics]System.Numerics.BigInteger)
    stloc D
    ldloc D
    ldc.i4.s 10
    call valuetype [System.Numerics]System.Numerics.BigInteger [System.Numerics]System.Numerics.BigInteger::op_Implicit(int32)
    ldloc p
    call valuetype [System.Numerics]System.Numerics.BigInteger [System.Numerics]System.Numerics.BigInteger::Pow(valuetype [System.Numerics]System.Numerics.BigInteger, int32)
    call int32 [System.Numerics]System.Numerics.BigInteger::Compare(valuetype [System.Numerics]System.Numerics.BigInteger, valuetype [System.Numerics]System.Numerics.BigInteger)
    brtrue CHECK
    ldc.i4.s 10
    call valuetype [System.Numerics]System.Numerics.BigInteger [System.Numerics]System.Numerics.BigInteger::op_Implicit(int32)
    ldloc p
    ldc.i4.1
    sub
    call valuetype [System.Numerics]System.Numerics.BigInteger [System.Numerics]System.Numerics.BigInteger::Pow(valuetype [System.Numerics]System.Numerics.BigInteger, int32)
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
    call int32 Program::'$fits'(int64, int32, bool, valuetype [System.Numerics]System.Numerics.BigInteger, int32)
    brfalse FOUND
    ldloc D
    ldc.i4.1
    call valuetype [System.Numerics]System.Numerics.BigInteger [System.Numerics]System.Numerics.BigInteger::op_Implicit(int32)
    call valuetype [System.Numerics]System.Numerics.BigInteger [System.Numerics]System.Numerics.BigInteger::op_Subtraction(valuetype [System.Numerics]System.Numerics.BigInteger, valuetype [System.Numerics]System.Numerics.BigInteger)
    stloc D2
    ldloc D2
    ldc.i4.s 10
    call valuetype [System.Numerics]System.Numerics.BigInteger [System.Numerics]System.Numerics.BigInteger::op_Implicit(int32)
    ldloc p
    ldc.i4.1
    sub
    call valuetype [System.Numerics]System.Numerics.BigInteger [System.Numerics]System.Numerics.BigInteger::Pow(valuetype [System.Numerics]System.Numerics.BigInteger, int32)
    call int32 [System.Numerics]System.Numerics.BigInteger::Compare(valuetype [System.Numerics]System.Numerics.BigInteger, valuetype [System.Numerics]System.Numerics.BigInteger)
    ldc.i4.0
    blt TRYUP
    ldloc m
    ldloc e2
    ldloc bnd
    ldloc D2
    ldloc t
    call int32 Program::'$fits'(int64, int32, bool, valuetype [System.Numerics]System.Numerics.BigInteger, int32)
    brtrue TRYUP
    ldloc D2
    stloc D
    br FOUND
TRYUP:
    ldloc D
    ldc.i4.1
    call valuetype [System.Numerics]System.Numerics.BigInteger [System.Numerics]System.Numerics.BigInteger::op_Implicit(int32)
    call valuetype [System.Numerics]System.Numerics.BigInteger [System.Numerics]System.Numerics.BigInteger::op_Addition(valuetype [System.Numerics]System.Numerics.BigInteger, valuetype [System.Numerics]System.Numerics.BigInteger)
    stloc D2
    ldloc D2
    ldc.i4.s 10
    call valuetype [System.Numerics]System.Numerics.BigInteger [System.Numerics]System.Numerics.BigInteger::op_Implicit(int32)
    ldloc p
    call valuetype [System.Numerics]System.Numerics.BigInteger [System.Numerics]System.Numerics.BigInteger::Pow(valuetype [System.Numerics]System.Numerics.BigInteger, int32)
    call int32 [System.Numerics]System.Numerics.BigInteger::Compare(valuetype [System.Numerics]System.Numerics.BigInteger, valuetype [System.Numerics]System.Numerics.BigInteger)
    ldc.i4.0
    bge NEXTP
    ldloc m
    ldloc e2
    ldloc bnd
    ldloc D2
    ldloc t
    call int32 Program::'$fits'(int64, int32, bool, valuetype [System.Numerics]System.Numerics.BigInteger, int32)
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
    call instance string [System.Numerics]System.Numerics.BigInteger::ToString()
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
    ret
  } // end of method Program::'$float'

  .method assembly hidebysig static float64 '$fpow'(float64 a, float64 b, string c) cil managed
  {
    .maxstack 8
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
    ldstr "RE-03 at "
    ldarg c
    ldstr ": float overflow"
    call string [mscorlib]System.String::Concat(string, string, string)
    call void Program::'$fail'(string)
    ret
  } // end of method Program::'$fpow'

  .method assembly hidebysig static int32 '$index'(int64 a, int32 b, string c) cil managed
  {
    .maxstack 8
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
    ret
  } // end of method Program::'$index'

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

} // end of class Program


