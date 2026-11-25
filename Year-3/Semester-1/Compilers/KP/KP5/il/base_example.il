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
.assembly base_example
{
  .hash algorithm 0x00008004
  .ver 0:0:0:0
}

.module base_example.exe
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
      ldsflda    int64 Program::total
      ldc.i8     0
      stind.i8
      ldsflda    bool Program::ready
      ldc.i4.0
      stind.i1
      ldstr      "RE-06 at 49:6: stack overflow"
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

  .class nested assembly sequential ansi sealed beforefieldinit Point
         extends [mscorlib]System.ValueType
  {
    .field public float64 x
    .field public float64 y
    .field public string label
  } // end of struct Point

  .method assembly hidebysig static float64[][] '$zero_[2][3]float'() cil managed
  {
    .maxstack 8
    .locals init (float64[][] r, int32 i)
    ldc.i4 2
    newarr float64[]
    stloc r
    ldc.i4.0
    stloc i
    br COND
LOOP:
    ldloc r
    ldloc i
    ldc.i4 3
    newarr float64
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
  } // end of method Program::'$zero_[2][3]float'

  .method assembly hidebysig static int64[] '$copy_[5]int'(int64[] a) cil managed
  {
    .maxstack 8
    ldarg a
    callvirt instance object [mscorlib]System.Array::Clone()
    castclass int64[]
    ret
  } // end of method Program::'$copy_[5]int'

  .method assembly hidebysig static valuetype Program/Point '$zero_Point'() cil managed
  {
    .maxstack 8
    .locals init (valuetype Program/Point r)
    ldloca r
    ldstr ""
    stfld string Program/Point::label
    ldloc r
    ret
  } // end of method Program::'$zero_Point'

  .field static string '$at'          // позиція операції, що може завершитися помилкою

  .field static int64 total

  .field static bool ready

  .method assembly hidebysig static int64 
          '<Main>factorial'(int64 n) cil managed
  {
     .maxstack  4
    .locals ()
    call       void [mscorlib]System.Runtime.CompilerServices.RuntimeHelpers::EnsureSufficientExecutionStack()
    ldarg      n
    ldc.i8     1
    cgt
    ldc.i4.0
    ceq
    brfalse    m1
    ldc.i8     1
    ret
m1:
    ldarg      n
    ldarg      n
    ldc.i8     1
    ldstr      "RE-02 at 26:24: integer overflow"
    stsfld     string Program::'$at'
    sub.ovf
    ldstr      "RE-06 at 26:13: stack overflow"
    stsfld     string Program::'$at'
    call       int64 Program::'<Main>factorial'(int64)
    ldstr      "RE-02 at 26:11: integer overflow"
    stsfld     string Program::'$at'
    mul.ovf
    ret
    
  } // end of method Program::'<Main>factorial'

  .method assembly hidebysig static void 
          '<Main>swap'(int64& a, int64& b) cil managed
  {
     .maxstack  2
    .locals (
       [0]  int64 t
     )
    call       void [mscorlib]System.Runtime.CompilerServices.RuntimeHelpers::EnsureSufficientExecutionStack()
    ldloca     t
    ldarg      a
    ldind.i8
    stind.i8
    ldarg      a
    ldarg      b
    ldind.i8
    stind.i8
    ldarg      b
    ldloc      t
    stind.i8
    ret
    
  } // end of method Program::'<Main>swap'

  .method assembly hidebysig static int64 
          '<Main>sum'(int64[] v) cil managed
  {
     .maxstack  6
    .locals (
       [0]  int64 s,
       [1]  int64 i
     )
    call       void [mscorlib]System.Runtime.CompilerServices.RuntimeHelpers::EnsureSufficientExecutionStack()
    ldloca     s
    ldc.i8     0
    stind.i8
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
    ldstr      "RE-02 at 39:27: integer overflow"
    stsfld     string Program::'$at'
    add.ovf
    stind.i8
    br         m1
m3:
    ldloca     s
    ldloc      s
    ldarg      v
    ldloc      i
    ldc.i4     5
    ldstr      "40:12"
    call       int32 Program::'$index'(int64, int32, string)
    ldelem.i8
    ldstr      "RE-02 at 40:9: integer overflow"
    stsfld     string Program::'$at'
    add.ovf
    stind.i8
    br         m2
m4:
    ldloc      s
    ret
    
  } // end of method Program::'<Main>sum'

  .method assembly hidebysig static float64 
          '<Main>distance'(valuetype Program/Point p) cil managed
  {
     .maxstack  4
    .locals ()
    call       void [mscorlib]System.Runtime.CompilerServices.RuntimeHelpers::EnsureSufficientExecutionStack()
    ldarga     p
    ldfld      float64 Program/Point::x
    ldc.r8     2.0
    ldstr      "46:13"
    call       float64 Program::'$fpow'(float64, float64, string)
    ldarga     p
    ldfld      float64 Program/Point::y
    ldc.r8     2.0
    ldstr      "46:22"
    call       float64 Program::'$fpow'(float64, float64, string)
    ldstr      "RE-03 at 46:17: float overflow"
    stsfld     string Program::'$at'
    add
    ckfinite
    ldc.r8     0.5
    ldstr      "46:27"
    call       float64 Program::'$fpow'(float64, float64, string)
    ret
    
  } // end of method Program::'<Main>distance'

  .method assembly hidebysig static void 
          '<Main>main'() cil managed
  {
     .maxstack  5
    .locals (
       [0]  int64 n,
       [1]  int64 m,
       [2]  int64[] data,
       [3]  float64[][] grid,
       [4]  float64 t,
       [5]  float64 x,
       [6]  int64 k,
       [7]  valuetype Program/Point p,
       [8]  float64 d,
       [9]  bool ok,
       [10]  int64 i
     )
    call       void [mscorlib]System.Runtime.CompilerServices.RuntimeHelpers::EnsureSufficientExecutionStack()
    ldloca     n
    ldc.i8     0
    stind.i8
    ldloca     m
    ldc.i8     0
    stind.i8
    ldloca     n
    ldstr      "51:11"
    call       int64 Program::'$scanInt'(string)
    stind.i8
    ldloca     m
    ldstr      "51:15"
    call       int64 Program::'$scanInt'(string)
    stind.i8
    ldloca     n
    ldloca     m
    ldstr      "RE-06 at 52:2: stack overflow"
    stsfld     string Program::'$at'
    call       void Program::'<Main>swap'(int64&, int64&)
    ldstr      "n ="
    ldstr      " "
    ldloc      n
    call       string [mscorlib]System.Convert::ToString(int64)
    call       string [mscorlib]System.String::Concat(string, string, string)
    ldstr      " "
    ldstr      "m ="
    call       string [mscorlib]System.String::Concat(string, string, string)
    ldstr      " "
    ldloc      m
    call       string [mscorlib]System.Convert::ToString(int64)
    call       string [mscorlib]System.String::Concat(string, string, string)
    ldstr      " "
    ldstr      "n! ="
    call       string [mscorlib]System.String::Concat(string, string, string)
    ldstr      " "
    ldloc      n
    ldc.i8     10
    ldstr      "53:53"
    call       int64 Program::'$mod'(int64, int64, string)
    ldstr      "RE-06 at 53:42: stack overflow"
    stsfld     string Program::'$at'
    call       int64 Program::'<Main>factorial'(int64)
    call       string [mscorlib]System.Convert::ToString(int64)
    call       string [mscorlib]System.String::Concat(string, string, string)
    call       void [mscorlib]System.Console::WriteLine(string)
    ldloca     data
    ldc.i4     5
    newarr     int64
    dup
    ldc.i4     0
    ldc.i8     3
    stelem.i8
    dup
    ldc.i4     1
    ldc.i8     -1
    stelem.i8
    dup
    ldc.i4     2
    ldc.i8     4
    stelem.i8
    dup
    ldc.i4     3
    ldc.i8     1
    stelem.i8
    dup
    ldc.i4     4
    ldc.i8     5
    stelem.i8
    stind.ref
    ldloca     grid
    call       float64[][] Program::'$zero_[2][3]float'()
    stind.ref
    ldloc      grid
    ldc.i4     1
    ldelem.ref
    ldc.i4     2
    ldelema    float64
    ldc.r8     2.0
    stind.r8
    ldsflda    int64 Program::total
    ldloc      data
    call       int64[] Program::'$copy_[5]int'(int64[])
    ldstr      "RE-06 at 58:10: stack overflow"
    stsfld     string Program::'$at'
    call       int64 Program::'<Main>sum'(int64[])
    stind.i8
    ldloca     t
    ldc.r8     36.6
    stind.r8
    ldloca     t
    ldloc      t
    ldloc      n
    conv.r8
    ldstr      "RE-03 at 61:8: float overflow"
    stsfld     string Program::'$at'
    add
    ckfinite
    stind.r8
    ldloca     x
    ldsfld     int64 Program::total
    conv.r8
    ldc.r8     2.0
    ldstr      "62:19"
    call       float64 Program::'$fdiv'(float64, float64, string)
    ldc.r8     21.0
    ldstr      "RE-03 at 62:22: float overflow"
    stsfld     string Program::'$at'
    sub
    ckfinite
    stind.r8
    ldloca     k
    ldloc      x
    neg
    ldstr      "RE-09 at 63:7: value out of int range"
    stsfld     string Program::'$at'
    conv.ovf.i8
    stind.i8
    ldloca     p
    call       valuetype Program/Point Program::'$zero_Point'()
    stobj      valuetype Program/Point
    ldloca     p
    ldflda     float64 Program/Point::x
    ldc.r8     3.0
    stind.r8
    ldloca     p
    ldflda     float64 Program/Point::y
    ldc.r8     4.0
    stind.r8
    ldloca     p
    ldflda     string Program/Point::label
    ldstr      ""
    stind.ref
    ldloca     d
    ldloc      p
    ldstr      "RE-06 at 69:7: stack overflow"
    stsfld     string Program::'$at'
    call       float64 Program::'<Main>distance'(valuetype Program/Point)
    stind.r8
    ldloca     ok
    ldc.i4.1
    stind.i1
    ldsflda    bool Program::ready
    ldloc      d
    ldc.r8     5.0
    clt
    ldc.i4.0
    ceq
    brfalse    m1
    ldloc      k
    ldc.i8     0
    ceq
    ldc.i4.0
    ceq
    br         m2
m1:
    ldc.i4.0
m2:
    brtrue     m3
    ldsfld     int64 Program::total
    ldc.i8     12
    ceq
    ldc.i4.0
    ceq
    br         m4
m3:
    ldc.i4.1
m4:
    stind.i1
m5:
    ldloc      k
    ldc.i8     10
    cgt
    brfalse    m6
    ldloca     k
    dup
    ldind.i8
    ldc.i8     1
    ldstr      "RE-02 at 74:4: integer overflow"
    stsfld     string Program::'$at'
    sub.ovf
    stind.i8
    br         m5
m6:
    ldloca     i
    ldc.i8     0
    stind.i8
m7:
    ldloc      i
    ldc.i8     3
    clt
    brfalse    m10
    br         m9
m8:
    ldloca     i
    dup
    ldind.i8
    ldc.i8     1
    ldstr      "RE-02 at 76:22: integer overflow"
    stsfld     string Program::'$at'
    add.ovf
    stind.i8
    br         m7
m9:
    ldloc      grid
    ldc.i4     1
    ldelem.ref
    ldc.i4     2
    ldelem.r8
    ldloc      i
    conv.r8
    cgt
    brfalse    m11
    ldloc      i
    call       string [mscorlib]System.Convert::ToString(int64)
    ldstr      " "
    call       string [mscorlib]System.String::Concat(string, string)
    call       void [mscorlib]System.Console::Write(string)
    br         m12
m11:
    ldloc      i
    ldc.i8     2
    ceq
    brfalse    m13
    ldstr      "last"
    call       void [mscorlib]System.Console::Write(string)
    br         m14
m13:
    ldstr      "-"
    call       void [mscorlib]System.Console::Write(string)
m14:
m12:
    br         m8
m10:
    call       void [mscorlib]System.Console::WriteLine()
    ldstr      "Krok:\t\"крок\" \\ 2026"
    ldstr      "\n"
    call       string [mscorlib]System.String::Concat(string, string)
    call       void [mscorlib]System.Console::Write(string)
    ldloc      t
    call       string Program::'$float'(float64)
    ldstr      " "
    ldloc      d
    call       string Program::'$float'(float64)
    call       string [mscorlib]System.String::Concat(string, string, string)
    ldstr      " "
    ldsfld     bool Program::ready
    call       string Program::'$bool'(bool)
    call       string [mscorlib]System.String::Concat(string, string, string)
    ldstr      " "
    ldloc      ok
    call       string Program::'$bool'(bool)
    call       string [mscorlib]System.String::Concat(string, string, string)
    ldstr      " "
    ldc.r8     0.0015
    call       string Program::'$float'(float64)
    call       string [mscorlib]System.String::Concat(string, string, string)
    ldstr      " "
    ldloc      x
    ldc.r8     -1.0
    clt
    call       string Program::'$bool'(bool)
    call       string [mscorlib]System.String::Concat(string, string, string)
    ldstr      " "
    ldc.i8     512
    call       string [mscorlib]System.Convert::ToString(int64)
    call       string [mscorlib]System.String::Concat(string, string, string)
    ldstr      " "
    ldloc      k
    call       string [mscorlib]System.Convert::ToString(int64)
    call       string [mscorlib]System.String::Concat(string, string, string)
    call       void [mscorlib]System.Console::WriteLine(string)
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

  .method assembly hidebysig static string '$bool'(bool a) cil managed
  {
    .maxstack 8
    ldarg a
    brtrue T
    ldstr "false"
    ret
T:
    ldstr "true"
    ret
  } // end of method Program::'$bool'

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

  .method assembly hidebysig static float64 '$fdiv'(float64 a, float64 b, string c) cil managed
  {
    .maxstack 8
    ldarg b
    ldc.r8 0.0
    bne.un NZ
    ldstr "RE-01 at "
    ldarg c
    ldstr ": division by zero"
    call string [mscorlib]System.String::Concat(string, string, string)
    call void Program::'$fail'(string)
NZ:
    ldarg a
    ldarg b
    div
    dup
    call bool [mscorlib]System.Double::IsInfinity(float64)
    brfalse OK
    ldstr "RE-03 at "
    ldarg c
    ldstr ": float overflow"
    call string [mscorlib]System.String::Concat(string, string, string)
    call void Program::'$fail'(string)
OK:
    ret
  } // end of method Program::'$fdiv'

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

  .method assembly hidebysig static int64 '$mod'(int64 a, int64 b, string c) cil managed
  {
    .maxstack 8
    ldarg b
    brtrue NZ
    ldstr "RE-01 at "
    ldarg c
    ldstr ": division by zero"
    call string [mscorlib]System.String::Concat(string, string, string)
    call void Program::'$fail'(string)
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
    ret
  } // end of method Program::'$mod'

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

  .method assembly hidebysig static int64 '$scanInt'(string a) cil managed
  {
    .maxstack 8
    .locals init (string w, int64 v)
    ldarg a
    call string Program::'$input'(string)
    stloc w
    ldloc w
    ldc.i4.4
    call class [mscorlib]System.Globalization.CultureInfo [mscorlib]System.Globalization.CultureInfo::get_InvariantCulture()
    ldloca v
    call bool [mscorlib]System.Int64::TryParse(string, valuetype [mscorlib]System.Globalization.NumberStyles, class [mscorlib]System.IFormatProvider, int64&)
    brtrue OK
    ldloc w
    ldstr "int"
    ldarg a
    call void Program::'$badInput'(string, string, string)
OK:
    ldloc v
    ret
  } // end of method Program::'$scanInt'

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


