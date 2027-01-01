import ghidra.app.script.GhidraScript; import ghidra.program.model.address.*; import ghidra.program.model.mem.*; import ghidra.program.model.listing.*;
import ghidra.app.decompiler.*; import ghidra.app.cmd.disassemble.*; import ghidra.app.cmd.function.*; import ghidra.program.model.lang.*; import java.io.*; import java.math.BigInteger; import java.util.*;
public class Dec extends GhidraScript { public void run() throws Exception {
 String[] a=getScriptArgs(); AddressSpace sp=currentProgram.getAddressFactory().getDefaultAddressSpace(); Memory m=currentProgram.getMemory();
 if(m.getBlock(sp.getAddress(0x100))==null){ m.createInitializedBlock("itcm",sp.getAddress(0),new FileInputStream(a[1]),0x4C36C,monitor,false); m.createUninitializedBlock("ram",sp.getAddress(0x20000000L),0x80000,false); m.createUninitializedBlock("rw",sp.getAddress(0x812B0000L),0x400000,false);}
 Register t=currentProgram.getLanguage().getRegister("TMode"); PrintWriter w=new PrintWriter(new FileWriter(a[0]));
 DecompInterface di=new DecompInterface(); di.openProgram(currentProgram);
 for(int i=2;i<a.length;i++){ Address x=sp.getAddress(Long.parseLong(a[i],16)); 
  ArmD(x,t); Function f=getFunctionAt(x); if(f==null) f=createFunction(x,"f_"+a[i]); if(f==null){w.println("// sem funcao "+a[i]);continue;}
  DecompileResults r=di.decompileFunction(f,90,monitor); w.println("// ==== "+a[i]+" "+f.getBody().getNumAddresses()); w.println(r.getDecompiledFunction()!=null?r.getDecompiledFunction().getC():r.getErrorMessage()); } w.close(); }
 void ArmD(Address x,Register t) throws Exception { if(getInstructionAt(x)==null){ ArmDisassembleCommand c=new ArmDisassembleCommand(x,null,true); c.applyTo(currentProgram);} } }
