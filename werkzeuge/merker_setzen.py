# Abbild wie Huaweis eigenes: Checkpoint-Merker nur UMOUNT|COMPACT_SUM (0x5), kein NAT_BITS, kein TRIMMED. Dazu encrypt wie in der Anleitung.
import struct,os,sys
from f2fs_checkpoint import *
f=os.open(sys.argv[1],os.O_RDWR); d=os.pread(f,10<<20,0); c=sb(d)['cp_blkaddr']
for pk in (c,c+512):
    t=cp(d,pk)['pack_total']
    for b in (pk,pk+t-1):
        x=bytearray(os.pread(f,4096,b*4096)); struct.pack_into('<I',x,132,0x5); struct.pack_into('<I',x,4092,crc(M,x[:4092])); os.pwrite(f,x,b*4096)
    os.pwrite(f,b'\0'*4096*(512-t),(pk+t)*4096)       # Reste der NAT-Bits am Ende des Segments leeren
