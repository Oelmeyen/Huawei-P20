import os,struct,sys
src,ziel,gesamt=sys.argv[1],sys.argv[2],int(sys.argv[3]); BS=4096; f=os.open(src,os.O_RDONLY); n=os.fstat(f).st_size
ch=[]; p=0; roh=0
def add(t,b,d=b''):
    if ch and ch[-1][0]==t and t!='r' and ch[-1][2]==d: ch[-1][1]+=b
    elif ch and ch[-1][0]=='r' and t=='r' and ch[-1][1]+b<=4096: ch[-1][1]+=b; ch[-1][2]+=d
    else: ch.append([t,b,d])
while p<n:
    try: a=os.lseek(f,p,os.SEEK_DATA)
    except OSError: a=n
    a=a//BS*BS
    if a>p: add('-',(a-p)//BS)
    if a>=n: break
    e=-(-os.lseek(f,a,os.SEEK_HOLE)//BS)*BS
    while a<e:
        d=os.pread(f,min(e-a,1<<20),a)
        for i in range(0,len(d),BS):
            b=d[i:i+BS]
            if b.count(0)==len(b): add('f',1,b'\0'*4)
            else: add('r',1,b); roh+=1
        a+=len(d)
    p=e
z=sum(c[1] for c in ch); assert z*BS<=gesamt; 
if z*BS<gesamt: add('-',gesamt//BS-z)
with open(ziel,'wb') as o:
    o.write(struct.pack('<IHHHHIIII',0xED26FF3A,1,0,28,12,BS,gesamt//BS,len(ch),0))
    for t,b,d in ch:
        o.write(struct.pack('<HHII',{'r':0xCAC1,'f':0xCAC2,'-':0xCAC3}[t],0,b,12+len(d))+d)
print('Abschnitte',len(ch),'Rohbloecke',roh,'Nullbloecke',sum(c[1] for c in ch if c[0]=='f'),'Dateigroesse',os.path.getsize(ziel))
