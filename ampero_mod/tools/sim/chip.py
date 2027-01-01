"""Chip simulado pelos testes de audio: o ADSP-21573, para o qual o firmware V1.7.0 foi montado (docs/GUIA-AMPERO2.md).
compila(fonte, work) -> .dxe; roda(dxe, work, limite em ms). Um simulador por vez: dois juntos ja deram captura vazia."""
import os, subprocess
CCES = r'C:\analog\cces\3.1.0'
CHIP = 'ADSP-21573'
LDF = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'harness_21573.ldf')

def compila(fonte, work):
    dxe = os.path.splitext(fonte)[0] + '.dxe'
    r = subprocess.run([os.path.join(CCES, 'cc21k.exe'), '-proc', CHIP, '-si-revision', 'any', '-char-size-8', '-O', '-c99', fonte, '-o', dxe, '-T', LDF],
                       cwd=work, capture_output=True, text=True)
    if r.returncode: raise SystemExit(r.stdout + r.stderr)
    return os.path.abspath(os.path.join(work, dxe))

def roda(dxe, work, limite):
    """o primeiro SHARC e o nucleo 1 para o CCES_runner (com 0: 'Invalid proc id')"""
    return subprocess.run([os.path.join(CCES, 'CCES_runner.exe'), '--target', 'ChipFactory Simulator', '--platform', CHIP + ' Functional-Sim', '--processor', CHIP,
                           '-c', '1,RUN_AFTER_LOAD,' + dxe, '--timeout', str(limite)], cwd=work, capture_output=True, text=True)
