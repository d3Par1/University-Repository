// Referenced Assemblies
.assembly extern mscorlib
{
  .publickeytoken = (B7 7A 5C 56 19 34 E0 89 )
  .ver 4:0:0:0
}

// Our assembly
.assembly '05_reference_params'
{
  .hash algorithm 0x00008004
  .ver 0:0:0:0
}

.module '05_reference_params.exe'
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
      ldstr      "RE-06 at 24:6: stack overflow"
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

  .method assembly hidebysig static void 
          '<Main>sort'(int64[]& a) cil managed
  {
     .maxstack  5
    .locals (
       [0]  int64 i,
       [1]  int64 j
     )
    call       void [mscorlib]System.Runtime.CompilerServices.RuntimeHelpers::EnsureSufficientExecutionStack()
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
    ldstr      "RE-02 at 15:24: integer overflow"
    stsfld     string Program::'$at'
    add.ovf
    stind.i8
    br         m1
m3:
    ldloca     j
    ldc.i8     0
    stind.i8
m5:
    ldloc      j
    ldc.i8     5
    ldloc      i
    ldstr      "RE-02 at 16:22: integer overflow"
    stsfld     string Program::'$at'
    sub.ovf
    clt
    brfalse    m8
    br         m7
m6:
    ldloca     j
    dup
    ldind.i8
    ldc.i8     1
    ldstr      "RE-02 at 16:27: integer overflow"
    stsfld     string Program::'$at'
    add.ovf
    stind.i8
    br         m5
m7:
    ldarg      a
    ldind.ref
    ldloc      j
    ldc.i4     6
    ldstr      "17:11"
    call       int32 Program::'$index'(int64, int32, string)
    ldelem.i8
    ldarg      a
    ldind.ref
    ldloc      j
    ldc.i8     1
    ldstr      "RE-02 at 17:23: integer overflow"
    stsfld     string Program::'$at'
    add.ovf
    ldc.i4     6
    ldstr      "17:21"
    call       int32 Program::'$index'(int64, int32, string)
    ldelem.i8
    cgt
    brfalse    m9
    ldarg      a
    ldind.ref
    ldloc      j
    ldc.i4     6
    ldstr      "18:15"
    call       int32 Program::'$index'(int64, int32, string)
    ldelema    int64
    ldarg      a
    ldind.ref
    ldloc      j
    ldc.i8     1
    ldstr      "RE-02 at 18:27: integer overflow"
    stsfld     string Program::'$at'
    add.ovf
    ldc.i4     6
    ldstr      "18:25"
    call       int32 Program::'$index'(int64, int32, string)
    ldelema    int64
    ldstr      "RE-06 at 18:5: stack overflow"
    stsfld     string Program::'$at'
    call       void Program::'<Main>swap'(int64&, int64&)
m9:
    br         m6
m8:
    br         m2
m4:
    ret
    
  } // end of method Program::'<Main>sort'

  .method assembly hidebysig static void 
          '<Main>main'() cil managed
  {
     .maxstack  4
    .locals (
       [0]  int64[] v,
       [1]  int64 i
     )
    call       void [mscorlib]System.Runtime.CompilerServices.RuntimeHelpers::EnsureSufficientExecutionStack()
    ldloca     v
    ldc.i4     6
    newarr     int64
    stind.ref
    ldloca     i
    ldc.i8     0
    stind.i8
m1:
    ldloc      i
    ldc.i8     6
    clt
    brfalse    m4
    br         m3
m2:
    ldloca     i
    dup
    ldind.i8
    ldc.i8     1
    ldstr      "RE-02 at 26:22: integer overflow"
    stsfld     string Program::'$at'
    add.ovf
    stind.i8
    br         m1
m3:
    ldloc      v
    ldloc      i
    ldc.i4     6
    ldstr      "27:14"
    call       int32 Program::'$index'(int64, int32, string)
    ldelema    int64
    ldstr      "27:12"
    call       int64 Program::'$scanInt'(string)
    stind.i8
    br         m2
m4:
    ldloca     v
    ldstr      "RE-06 at 29:2: stack overflow"
    stsfld     string Program::'$at'
    call       void Program::'<Main>sort'(int64[]&)
    ldloc      v
    ldc.i4     0
    ldelem.i8
    call       string [mscorlib]System.Convert::ToString(int64)
    ldstr      " "
    ldloc      v
    ldc.i4     1
    ldelem.i8
    call       string [mscorlib]System.Convert::ToString(int64)
    call       string [mscorlib]System.String::Concat(string, string, string)
    ldstr      " "
    ldloc      v
    ldc.i4     2
    ldelem.i8
    call       string [mscorlib]System.Convert::ToString(int64)
    call       string [mscorlib]System.String::Concat(string, string, string)
    ldstr      " "
    ldloc      v
    ldc.i4     3
    ldelem.i8
    call       string [mscorlib]System.Convert::ToString(int64)
    call       string [mscorlib]System.String::Concat(string, string, string)
    ldstr      " "
    ldloc      v
    ldc.i4     4
    ldelem.i8
    call       string [mscorlib]System.Convert::ToString(int64)
    call       string [mscorlib]System.String::Concat(string, string, string)
    ldstr      " "
    ldloc      v
    ldc.i4     5
    ldelem.i8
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


