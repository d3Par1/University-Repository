// Referenced Assemblies
.assembly extern mscorlib
{
  .publickeytoken = (B7 7A 5C 56 19 34 E0 89 )
  .ver 4:0:0:0
}

// Our assembly
.assembly loop
{
  .hash algorithm 0x00008004
  .ver 0:0:0:0
}

.module loop.exe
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

  .field static string '$at'          // позиція операції, що може завершитися помилкою

  .method assembly hidebysig static void 
          '<Main>main'() cil managed
  {
     .maxstack  4
    .locals (
       [0]  int64 s,
       [1]  int64 i
     )
    call       void [mscorlib]System.Runtime.CompilerServices.RuntimeHelpers::EnsureSufficientExecutionStack()
    ldloca     s
    ldc.i8     0
    stind.i8
    ldloca     i
    ldc.i8     1
    stind.i8
m1:
    ldloc      i
    ldc.i8     4
    cgt
    ldc.i4.0
    ceq
    brfalse    m4
    br         m3
m2:
    ldloca     i
    dup
    ldind.i8
    ldc.i8     1
    ldstr      "RE-02 at 7:23: integer overflow"
    stsfld     string Program::'$at'
    add.ovf
    stind.i8
    br         m1
m3:
    ldloca     s
    ldloc      s
    ldloc      i
    ldstr      "RE-02 at 8:9: integer overflow"
    stsfld     string Program::'$at'
    add.ovf
    stind.i8
    br         m2
m4:
m5:
    ldloc      s
    ldc.i8     3
    cgt
    brfalse    m6
    ldloca     s
    ldloc      s
    ldc.i8     2
    ldstr      "11:9"
    call       int64 Program::'$div'(int64, int64, string)
    stind.i8
    br         m5
m6:
    ldloc      s
    call       void [mscorlib]System.Console::WriteLine(int64)
    ret
    
  } // end of method Program::'<Main>main'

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

} // end of class Program


