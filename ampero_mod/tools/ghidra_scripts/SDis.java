import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.*;
import ghidra.program.model.listing.*;
import ghidra.program.model.mem.*;
import java.io.*;
public class SDis extends GhidraScript {
  public void run() throws Exception {
    String[] a=getScriptArgs();
    PrintWriter pw=new PrintWriter(new FileWriter(a[0]));
    for (MemoryBlock b: currentProgram.getMemory().getBlocks()) pw.println("// block "+b.getName()+" "+b.getStart()+"-"+b.getEnd());
    for(int i=1;i<a.length;i++){
      String[] p=a[i].split("_");
      Address s=toAddr("sw:"+p[0]); int n=Integer.parseInt(p[1]);
      pw.println("=== "+s);
      disassemble(s);
      Address cur=s;
      for(int k=0;k<n;k++){
        Instruction ins=getInstructionAt(cur);
        if(ins==null){ disassemble(cur); ins=getInstructionAt(cur);}
        if(ins==null){ byte[] rb=new byte[2]; try{currentProgram.getMemory().getBytes(cur,rb);}catch(Exception e){} pw.println(cur+"  ?? "+String.format("%02x%02x",rb[0],rb[1])); cur=cur.add(2); continue;}
        StringBuilder hb=new StringBuilder(); for(byte x:ins.getBytes()) hb.append(String.format("%02x",x));
        pw.println(cur+"  "+hb+"  "+ins);
        cur=cur.add(ins.getLength());
      }
    }
    pw.close();
  }
}
