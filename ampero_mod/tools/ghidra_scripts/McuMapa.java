import ghidra.app.script.GhidraScript;
import java.nio.file.*;
import java.io.*;
// preScript: acrescenta o bloco de telas (SDRAM) ao ITCM importado em 0. args: <s0.bin> 
public class McuMapa extends GhidraScript {
  public void run() throws Exception {
    byte[] b=Files.readAllBytes(Paths.get(getScriptArgs()[0]));
    int ini=0x4c388, n=0x4b2c14-ini; byte[] c=java.util.Arrays.copyOfRange(b,ini,ini+n);
    currentProgram.getMemory().createInitializedBlock("telas",toAddr(0x80DB3AD0L+ini),new ByteArrayInputStream(c),n,monitor,false).setExecute(true);
  }
}
