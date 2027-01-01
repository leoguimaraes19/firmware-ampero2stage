import ghidra.app.script.GhidraScript;
import ghidra.app.decompiler.*;
import ghidra.app.cmd.disassemble.ArmDisassembleCommand;
import ghidra.program.model.address.*;
import ghidra.program.model.listing.*;
import java.io.*;
// args: <saida.c> <hex>...  decompila as funcoes que comecam nesses enderecos (Thumb); atalhos movw/movt/bx viram o nome do alvo
public class McuDecomp extends GhidraScript {
  public void run() throws Exception {
    String[] a=getScriptArgs(); PrintWriter w=new PrintWriter(new FileWriter(a[0]));
    DecompInterface d=new DecompInterface(); d.openProgram(currentProgram);
    for(int i=1;i<a.length;i++){
      Address p=toAddr(Long.parseLong(a[i],16)&~1L);
      new ArmDisassembleCommand(p,null,true).applyTo(currentProgram);
      Function f=getFunctionAt(p); if(f==null) f=createFunction(p,"F_"+a[i]);
      if(f==null){ w.println("// sem funcao em "+a[i]); continue; }
      DecompileResults r=d.decompileFunction(f,60,monitor);
      w.println("// ==== "+p+" fim "+f.getBody().getMaxAddress());
      w.println(r.getDecompiledFunction()==null? "// "+r.getErrorMessage() : r.getDecompiledFunction().getC());
    }
    w.close();
  }
}
