// Referenced Assemblies
.assembly extern mscorlib
{
  .publickeytoken = (B7 7A 5C 56 19 34 E0 89 )
  .ver 4:0:0:0
}

// Our assembly
.assembly 'nested'
{
  .hash algorithm 0x00008004
  .ver 0:0:0:0
}

.module 'nested.exe'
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
      ldstr      "RE-06 at 5:6: stack overflow"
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

  .method assembly hidebysig static int64[][] '$zero_[2][3]int'() cil managed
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
    ldc.i4 3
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
  } // end of method Program::'$zero_[2][3]int'

  .field static string '$at'          // позиція операції, що може завершитися помилкою

  .method assembly hidebysig static void 
          '<Main>main'() cil managed
  {
     .maxstack  8
    .locals (
       [0]  int64[][] m,
       [1]  int64 i,
       [2]  int64 j
     )
    call       void [mscorlib]System.Runtime.CompilerServices.RuntimeHelpers::EnsureSufficientExecutionStack()
    ldloca     m
    call       int64[][] Program::'$zero_[2][3]int'()
    dup
    ldc.i4     0
    ldc.i4     3
    newarr     int64
    dup
    ldc.i4     0
    ldc.i8     1
    stelem.i8
    dup
    ldc.i4     1
    ldc.i8     2
    stelem.i8
    dup
    ldc.i4     2
    ldc.i8     3
    stelem.i8
    stelem.ref
    dup
    ldc.i4     1
    ldc.i4     3
    newarr     int64
    dup
    ldc.i4     0
    ldc.i8     4
    stelem.i8
    dup
    ldc.i4     1
    ldc.i8     5
    stelem.i8
    dup
    ldc.i4     2
    ldc.i8     6
    stelem.i8
    stelem.ref
    stind.ref
    ldloca     i
    ldc.i8     0
    stind.i8
m1:
    ldloc      i
    ldc.i8     2
    clt
    brfalse    m4
    br         m3
m2:
    ldloca     i
    dup
    ldind.i8
    ldc.i8     1
    ldstr      "RE-02 at 7:22: integer overflow"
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
    ldc.i8     3
    clt
    brfalse    m8
    br         m7
m6:
    ldloca     j
    dup
    ldind.i8
    ldc.i8     1
    ldstr      "RE-02 at 8:23: integer overflow"
    stsfld     string Program::'$at'
    add.ovf
    stind.i8
    br         m5
m7:
    ldloc      m
    ldloc      i
    ldc.i4     2
    ldstr      "9:8"
    call       int32 Program::'$index'(int64, int32, string)
    ldelem.ref
    ldloc      j
    ldc.i4     3
    ldstr      "9:11"
    call       int32 Program::'$index'(int64, int32, string)
    ldelem.i8
    ldc.i8     2
    ldstr      "9:14"
    call       int64 Program::'$mod'(int64, int64, string)
    ldc.i8     0
    ceq
    brfalse    m9
    ldloc      m
    ldloc      i
    ldc.i4     2
    ldstr      "10:9"
    call       int32 Program::'$index'(int64, int32, string)
    ldelem.ref
    ldloc      j
    ldc.i4     3
    ldstr      "10:12"
    call       int32 Program::'$index'(int64, int32, string)
    ldelem.i8
    ldc.i8     4
    cgt
    brfalse    m10
    ldloc      m
    ldloc      i
    ldc.i4     2
    ldstr      "11:19"
    call       int32 Program::'$index'(int64, int32, string)
    ldelem.ref
    ldloc      j
    ldc.i4     3
    ldstr      "11:22"
    call       int32 Program::'$index'(int64, int32, string)
    ldelem.i8
    call       string [mscorlib]System.Convert::ToString(int64)
    ldstr      " "
    ldstr      "велике парне"
    call       string [mscorlib]System.String::Concat(string, string, string)
    call       void [mscorlib]System.Console::WriteLine(string)
    br         m11
m10:
    ldloc      m
    ldloc      i
    ldc.i4     2
    ldstr      "13:17"
    call       int32 Program::'$index'(int64, int32, string)
    ldelem.ref
    ldloc      j
    ldc.i4     3
    ldstr      "13:20"
    call       int32 Program::'$index'(int64, int32, string)
    ldelem.i8
    call       string [mscorlib]System.Convert::ToString(int64)
    ldstr      " "
    call       string [mscorlib]System.String::Concat(string, string)
    call       void [mscorlib]System.Console::Write(string)
m11:
m9:
    br         m6
m8:
    br         m2
m4:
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

} // end of class Program


