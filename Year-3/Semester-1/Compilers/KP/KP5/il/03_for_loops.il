// Referenced Assemblies
.assembly extern mscorlib
{
  .publickeytoken = (B7 7A 5C 56 19 34 E0 89 )
  .ver 4:0:0:0
}

// Our assembly
.assembly '03_for_loops'
{
  .hash algorithm 0x00008004
  .ver 0:0:0:0
}

.module '03_for_loops.exe'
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
     .maxstack  5
    .locals (
       [0]  int64 n,
       [1]  int64 digits,
       [2]  int64 i,
       [3]  int64 j,
       [4]  int64 k
     )
    call       void [mscorlib]System.Runtime.CompilerServices.RuntimeHelpers::EnsureSufficientExecutionStack()
    ldloca     n
    ldc.i8     0
    stind.i8
    ldloca     n
    ldstr      "8:11"
    call       int64 Program::'$scanInt'(string)
    stind.i8
    ldloca     digits
    ldc.i8     0
    stind.i8
m1:
    ldloc      n
    ldc.i8     0
    cgt
    brfalse    m2
    ldloca     digits
    ldloc      digits
    ldloc      n
    ldc.i8     10
    ldstr      "13:22"
    call       int64 Program::'$mod'(int64, int64, string)
    ldstr      "RE-02 at 13:19: integer overflow"
    stsfld     string Program::'$at'
    add.ovf
    stind.i8
    ldloca     n
    ldloc      n
    ldc.i8     10
    ldstr      "14:9"
    call       int64 Program::'$div'(int64, int64, string)
    stind.i8
    br         m1
m2:
    ldstr      "сума цифр:"
    ldstr      " "
    ldloc      digits
    call       string [mscorlib]System.Convert::ToString(int64)
    call       string [mscorlib]System.String::Concat(string, string, string)
    call       void [mscorlib]System.Console::WriteLine(string)
    ldloca     i
    ldc.i8     1
    stind.i8
m3:
    ldloc      i
    ldc.i8     3
    cgt
    ldc.i4.0
    ceq
    brfalse    m6
    br         m5
m4:
    ldloca     i
    dup
    ldind.i8
    ldc.i8     1
    ldstr      "RE-02 at 19:23: integer overflow"
    stsfld     string Program::'$at'
    add.ovf
    stind.i8
    br         m3
m5:
    ldloca     j
    ldc.i8     1
    stind.i8
m7:
    ldloc      j
    ldc.i8     3
    cgt
    ldc.i4.0
    ceq
    brfalse    m10
    br         m9
m8:
    ldloca     j
    dup
    ldind.i8
    ldc.i8     1
    ldstr      "RE-02 at 20:24: integer overflow"
    stsfld     string Program::'$at'
    add.ovf
    stind.i8
    br         m7
m9:
    ldloc      i
    ldloc      j
    ldstr      "RE-02 at 21:15: integer overflow"
    stsfld     string Program::'$at'
    mul.ovf
    call       string [mscorlib]System.Convert::ToString(int64)
    ldstr      "\t"
    call       string [mscorlib]System.String::Concat(string, string)
    call       void [mscorlib]System.Console::Write(string)
    br         m8
m10:
    call       void [mscorlib]System.Console::WriteLine()
    br         m4
m6:
    ldloca     k
    ldc.i8     10
    stind.i8
m11:
    ldloc      k
    ldc.i8     0
    cgt
    brfalse    m14
    br         m13
m12:
    ldloca     k
    dup
    ldind.i8
    ldc.i8     1
    ldstr      "RE-02 at 27:23: integer overflow"
    stsfld     string Program::'$at'
    sub.ovf
    stind.i8
    br         m11
m13:
    ldloca     k
    ldloc      k
    ldc.i8     2
    ldstr      "RE-02 at 28:9: integer overflow"
    stsfld     string Program::'$at'
    sub.ovf
    stind.i8
    ldloc      k
    call       string [mscorlib]System.Convert::ToString(int64)
    ldstr      " "
    call       string [mscorlib]System.String::Concat(string, string)
    call       void [mscorlib]System.Console::Write(string)
    br         m12
m14:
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

  .method assembly hidebysig static int64 '$div'(int64 a, int64 b, string c) cil managed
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
    ldarg a
    ldc.i8 -9223372036854775808
    bne.un OK
    ldstr "RE-02 at "
    ldarg c
    ldstr ": integer overflow"
    call string [mscorlib]System.String::Concat(string, string, string)
    call void Program::'$fail'(string)
OK:
    ldarg a
    ldarg b
    div
    ret
  } // end of method Program::'$div'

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


