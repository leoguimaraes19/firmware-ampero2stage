/* HTFW unpacker: header + one LZO1X stream. usage: htfw IN OUT */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
typedef uint8_t u8;
#define DIE(m) do{fprintf(stderr,"%s ip=%zx op=%zx\n",m,ip,op);return 1;}while(0)
#define NI(n) if(ip+(n)>il)DIE("in overrun")
int main(int c,char**v){FILE*f=fopen(v[1],"rb");fseek(f,0,2);size_t il=ftell(f);rewind(f);u8*in=malloc(il);if(fread(in,1,il,f)!=il)return 1;
size_t ol=0x98+4<=il?*(uint32_t*)(in+0x98):0,op=0,ip=0x9c;u8*out=malloc(ol);size_t t,m,st=0;
#define LIT(n) do{size_t k=(n);NI(k);if(op+k>ol)DIE("out overrun");memcpy(out+op,in+ip,k);op+=k;ip+=k;}while(0)
#define EXT(b) do{while(1){NI(1);if(in[ip])break;t+=255;ip++;}t+=(b)+in[ip++];}while(0)
if(in[ip]>17){t=in[ip++]-17;LIT(t);st=t<4?t:4;}
for(;;){NI(1);t=in[ip++];size_t len,nx;
 if(t<16){ if(st==0){ if(!t)EXT(15); LIT(t+3); st=4; continue;}
  NI(1); nx=t&3; if(st==4){m=0x801+(t>>2)+((size_t)in[ip++]<<2);len=3;} else {m=1+(t>>2)+((size_t)in[ip++]<<2);len=2;} }
 else if(t>=64){NI(1);nx=t&3;m=1+((t>>2)&7)+((size_t)in[ip++]<<3);len=(t>>5)+1;}
 else if(t>=32){t&=31;if(!t)EXT(31);len=t+2;NI(2);m=1+(in[ip]>>2)+((size_t)in[ip+1]<<6);nx=in[ip]&3;ip+=2;}
 else {size_t h=(t&8)<<11;t&=7;if(!t)EXT(7);len=t+2;NI(2);m=h+(in[ip]>>2)+((size_t)in[ip+1]<<6);nx=in[ip]&3;ip+=2;if(!m)break;m+=0x4000;}
 if(m>op)DIE("bad dist"); if(op+len>ol)DIE("out overrun"); while(len--){out[op]=out[op-m];op++;}
 LIT(nx);st=nx;}
printf("declared %zx got %zx; input %zx used %zx\n",ol,op,il,ip);f=fopen(v[2],"wb");fwrite(out,1,op,f);fclose(f);return op!=ol||ip!=il;}
