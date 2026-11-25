// Referenced Assemblies
.assembly extern mscorlib
{
  .publickeytoken = (B7 7A 5C 56 19 34 E0 89 )
  .ver 4:0:0:0
}

// Our assembly
.assembly 'array'
{
  .hash algorithm 0x00008004
  .ver 0:0:0:0
}

.module 'array.exe'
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
      ldstr      "RE-06 at 11:6: stack overflow"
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
          '<Main>main'() cil managed
  {
     .maxstack  5
    .locals (
       [0]  int64[] v,
       [1]  int64 i
     )
    call       void [mscorlib]System.Runtime.CompilerServices.RuntimeHelpers::EnsureSufficientExecutionStack()
    ldloca     v
    ldc.i4     3
    newarr     int64
    dup
    ldc.i4     0
    ldc.i8     7
    stelem.i8
    dup
    ldc.i4     1
    ldc.i8     2
    stelem.i8
    dup
    ldc.i4     2
    ldc.i8     5
    stelem.i8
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
    ldstr      "RE-02 at 13:22: integer overflow"
    stsfld     string Program::'$at'
    add.ovf
    stind.i8
    br         m1
m3:
    ldloc      v
    ldloc      i
    ldc.i4     3
    ldstr      "14:7"
    call       int32 Program::'$index'(int64, int32, string)
    ldelem.i8
    ldloc      v
    ldloc      i
    ldc.i8     1
    ldstr      "RE-02 at 14:16: integer overflow"
    stsfld     string Program::'$at'
    add.ovf
    ldc.i4     3
    ldstr      "14:14"
    call       int32 Program::'$index'(int64, int32, string)
    ldelem.i8
    cgt
    brfalse    m5
    ldloc      v
    ldloc      i
    ldc.i4     3
    ldstr      "15:11"
    call       int32 Program::'$index'(int64, int32, string)
    ldelema    int64
    ldloc      v
    ldloc      i
    ldc.i8     1
    ldstr      "RE-02 at 15:20: integer overflow"
    stsfld     string Program::'$at'
    add.ovf
    ldc.i4     3
    ldstr      "15:18"
    call       int32 Program::'$index'(int64, int32, string)
    ldelema    int64
    ldstr      "RE-06 at 15:4: stack overflow"
    stsfld     string Program::'$at'
    call       void Program::'<Main>swap'(int64&, int64&)
m5:
    br         m2
m4:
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

} // end of class Program


