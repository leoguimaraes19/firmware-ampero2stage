use sharc::{NullBus, Sharc, Ureg, mem::{ExtMem, Width}, plus::{bytes, sysmem}};
use std::io::Write;
fn wr(s: &mut Sharc, a: u32, v: u32) -> bool {
    if a < 0x0100_0000 { match bytes::word_of(a) { Some((w, _)) => s.write_dm32(w, &[v]).is_ok(), None => false } }
    else { match sysmem::nw_of_byte(a) { Some(w) => s.side.ext.as_mut().unwrap().write(w, Width::W32, v as u64), None => false } }
}
fn rd(s: &mut Sharc, a: u32) -> u32 {
    if a < 0x0100_0000 { bytes::word_of(a).and_then(|(w, _)| s.read_dm32(w)).unwrap_or(0xDEAD) }
    else { sysmem::nw_of_byte(a).and_then(|w| s.side.ext.as_mut().unwrap().read(w, Width::W32)).unwrap_or(0xDEAD) as u32 }
}
// uso: roda <lista: "endereco arquivo"> <pc> <palavras de captura> <saida.bin> <max instrucoes>
fn main() {
    let a: Vec<String> = std::env::args().collect();
    let mut s = Sharc::new(450_000_000);
    s.set_cpu(sharc_isa::target::Cpu::Adsp2156x);
    for l in std::fs::read_to_string(&a[1]).unwrap().lines() {
        let (ad, f) = l.split_once(' ').unwrap(); let ad = u32::from_str_radix(ad, 16).unwrap();
        let mut d = std::fs::read(f).unwrap(); while d.len() % 4 != 0 { d.push(0) }
        let mut bad = 0; for (k, c) in d.chunks(4).enumerate() { if !wr(&mut s, ad + 4 * k as u32, u32::from_le_bytes(c.try_into().unwrap())) { bad += 1 } }
        if bad > 0 { println!("{ad:x}: {bad} palavras fora da memoria simulada, de {}", d.len() / 4) }
    }
    for (r, v) in [(0x25, 0), (0x26, 1), (0x27, u32::MAX), (0x2d, 0), (0x2e, 1), (0x2f, u32::MAX)] { s.set_reg(Ureg(r), v) }
    for k in 0..16 { s.set_reg(Ureg(0x30 + k), 0) }
    s.set_reg(Ureg(0x17), 0x857F_FF00); s.set_reg(Ureg(0x16), 0x857F_FF00);
    s.set_reg(Ureg::MODE1, 0x0101_0000);
    s.core.pc = u32::from_str_radix(&a[2], 16).unwrap();
    let max: u64 = a[5].parse().unwrap(); let mut bus = NullBus; let mut n = 0u64; let mut hist = vec![0u32; 64]; let info = 0x87F0_0000u32;
    let mut tr = std::env::var("TR").ok().map(|t| { let v: Vec<u32> = t.split(',').map(|x| u32::from_str_radix(x, 16).unwrap()).collect(); (v[0], v[1], v[2]) });
    let mut vis = 0usize; let mut cyc = vec![[0u64; 3]; 12]; let (mut last, mut from) = (0u32, 0u64);
    while !s.core.idle && n < max {
        hist[(n % 64) as usize] = s.core.pc; n += 1;
        if let Some((lo, hi, c)) = tr.as_mut() { if s.core.pc >= *lo && s.core.pc <= *hi && *c > 0 { *c -= 1; let r: Vec<String> = [0u8,1,2,4,8,12,13,0x12,0x14].iter().map(|k| format!("{:x}", s.reg(Ureg(*k)))).collect(); println!("{:x}: R0 R1 R2 R4 R8 R12 R13 I2 I4 = {}", s.core.pc, r.join(" ")) } }
        if let Err(e) = s.step(&mut bus) { println!("PAROU {e:?}"); break }
        if s.side.unimpl.len() != vis { vis = s.side.unimpl.len(); if s.side.unimpl.last().unwrap().contains("undefined") { println!("PAROU opcode"); break } }
        if n % 64 == 0 { let t = rd(&mut s, info + 16); if t != last { if t != 0 { from = n } else { let c = &mut cyc[last as usize - 1]; c[0] += n - from; c[1] += 1; c[2] = c[2].max(n - from) } last = t } }
    }
    println!("instrucoes {n} pc {:x} idle {}", s.core.pc, s.core.idle);
    let st: Vec<String> = (0..40).map(|k| format!("{:x}", rd(&mut s, info + 4 * k))).collect(); println!("INFO {}", st.join(" "));
    for (p, c) in cyc.iter().enumerate() { if c[1] > 0 { println!("pos {p}: {} instrucoes por bloco em media, maximo {}", c[0] / c[1], c[2]) } }
    if !s.core.idle { let h: Vec<String> = (0..40).map(|k| format!("{:x}", hist[((n + 24 + k) % 64) as usize])).collect(); println!("ultimos pc {}", h.join(" ")) }
    for m in s.side.unimpl.iter().filter(|m| !m.contains("own DAG")).take(25) { println!("aviso: {m}") }
    let w: u32 = a[3].parse().unwrap(); let mut f = std::io::BufWriter::new(std::fs::File::create(&a[4]).unwrap());
    for k in 0..w { f.write_all(&rd(&mut s, 0x8600_0000 + 4 * k).to_le_bytes()).unwrap() }
}
