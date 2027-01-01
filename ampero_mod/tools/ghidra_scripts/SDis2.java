import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.*;
import ghidra.program.model.listing.*;
import ghidra.program.model.mem.*;
import java.io.*;
// Desmontagem linear com recuperacao de instrucoes SHARC+ (variantes de tamanho de acesso)
public class SDis2 extends GhidraScript {
  Memory mem;
  int u16(Address a) throws Exception { return ((mem.getByte(a)&0xff)<<8)|(mem.getByte(a.add(1))&0xff); }
  Instruction tryAt(Address a) throws Exception {
    Instruction i=getInstructionAt(a); if(i!=null) return i;
    try { disassemble(a); } catch(Exception e){}
    return getInstructionAt(a);
  }
  public void run() throws Exception {
    String[] a=getScriptArgs(); mem=currentProgram.getMemory();
    PrintWriter pw=new PrintWriter(new FileWriter(a[0]));
    for(int k=1;k<a.length;k++){
      String[] p=a[k].split("_");
      Address cur=toAddr("sw:"+p[0]); int n=Integer.parseInt(p[1]);
      pw.println("=== "+cur);
      for(int c=0;c<n;c++){
        int w0=u16(cur);
        int hi=w0>>8;
        if(hi==0x1a||hi==0x1b||hi==0x15){
          int w1=u16(cur.add(2)), w2=u16(cur.add(4));
          long v=((long)w1<<16)|w2;
          String s;
          if(hi==0x1a) s=String.format("R%d = DM(0x%08x) (sz%d)",w0&0xf,v,(w0>>4)&0xf);
          else if(hi==0x1b) s=String.format("DM(0x%08x) = R%d (sz%d)",v,w0&0xf,(w0>>4)&0xf);
          else s=String.format("[15xx] op=%04x imm=0x%08x (%d)",w0,v,(int)v);
          pw.println(cur+String.format("  %04x%04x%04x  *",w0,w1,w2)+s);
          cur=cur.add(6); continue;
        }
        Instruction ins=tryAt(cur);
        if(ins==null){
          // tenta variantes: bits baixos do byte 3 (32-bit) ou do byte 5 (48-bit) = 11
          String got=null; int len=0;
          for(int L: new int[]{4,6}){
            byte[] orig=new byte[L]; mem.getBytes(cur,orig);
            byte[] t=orig.clone(); int sz=t[L-1]&3; t[L-1]=(byte)(t[L-1]|3);
            if(sz==3) continue;
            clearListing(cur,cur.add(15));
            setBytes(cur,t);
            Instruction j=tryAt(cur);
            if(j!=null && j.getLength()==L){ got=j.toString()+"  {sz="+sz+"}"; len=L; }
            clearListing(cur,cur.add(15));
            setBytes(cur,orig);
            if(got!=null){
              StringBuilder hb=new StringBuilder(); for(byte x:orig) hb.append(String.format("%02x",x));
              pw.println(cur+"  "+hb+"  *"+got); break;
            }
          }
          if(got==null){ pw.println(cur+String.format("  ?? %04x",w0)); cur=cur.add(2); }
          else cur=cur.add(len);
          continue;
        }
        StringBuilder hb=new StringBuilder(); for(byte x:ins.getBytes()) hb.append(String.format("%02x",x));
        pw.println(cur+"  "+hb+"  "+ins);
        cur=cur.add(ins.getLength());
      }
    }
    pw.close();
  }
}
