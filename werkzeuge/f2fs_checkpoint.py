# F2FS-Checkpoints lesen und Merker setzen. Pruefsumme wie f2fs_cal_crc32(F2FS_SUPER_MAGIC, ...)
import struct,sys
M=0xF2F52010
def crc(c,b):
    for x in b:
        c^=x
        for _ in range(8): c=(c>>1)^(0xEDB88320 if c&1 else 0)
    return c&0xffffffff
def sb(d,o=1024):
    f=struct.unpack_from('<IHHIIIIIIIQIIIIIIIIIIII',d,o); return dict(zip('magic major minor log_sector log_sectors_blk log_blk log_seg segs_sec secs_zone csum_off blocks section_cnt segment_cnt seg_ckpt seg_sit seg_nat seg_ssa seg_main segment0 cp_blkaddr sit_blkaddr nat_blkaddr ssa_blkaddr main_blkaddr'.split(),f))
def feat(d,o=1024):   # nach uuid(16)+volume_name(1024)+extension_count(4)+ext(64*8)+cp_payload(4)+version(256)+init_version(256)
    p=o+0x60+12; # root/node/meta ino
    p=o+ (0x6c); uu=p; p+=16+1024; n=struct.unpack_from('<I',d,p)[0]; p+=4+512; pay=struct.unpack_from('<I',d,p)[0]; p+=4; v=d[p:p+256].split(b'\0')[0]; p+=256; iv=d[p:p+256].split(b'\0')[0]; p+=256; fe=struct.unpack_from('<I',d,p)[0]; return dict(ext=n,payload=pay,version=v.decode(errors='replace')[:90],feature=hex(fe),enc_level=d[p+4])
def cp(d,b):
    o=b*4096; f=struct.unpack_from('<QQQIII',d,o); g=struct.unpack_from('<III',d,o+132)
    fl=struct.unpack_from('<I',d,o+132)[0]; r=dict(ver=hex(f[0]),user_blocks=f[1],valid=f[2],rsvd=f[3],ovp=f[4],free=f[5],flags=hex(fl),pack_total=struct.unpack_from('<I',d,o+136)[0],csum_off=struct.unpack_from('<I',d,o+164)[0])
    c=r['csum_off']; r['crc_ok']= c<=4092 and struct.unpack_from('<I',d,o+c)[0]==crc(M,d[o:o+c]); return r
if __name__=='__main__':
    d=open(sys.argv[1],'rb').read(10<<20); s=sb(d); print(s); print(feat(d))
    c=s['cp_blkaddr']
    for pk in (c,c+512):
        r=cp(d,pk); print(pk,r); 
        if 0<r['pack_total']<600: print('   Ende',cp(d,pk+r['pack_total']-1))
