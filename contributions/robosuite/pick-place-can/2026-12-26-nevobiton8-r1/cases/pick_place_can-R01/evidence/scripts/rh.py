"""Read-only seekable HTTP file over one keep-alive connection (LRU blocks), for h5py."""
import io, http.client, urllib.parse, collections
class H(io.RawIOBase):
    def __init__(s,url,bs=16384,n=600):
        u=urllib.parse.urlparse(url);s.host=u.netloc;s.path=u.path;s.p=0;s.bs=bs;s.n=n;s.c=collections.OrderedDict();s.got=0;s.req=0;s.k=None
        c=http.client.HTTPConnection(s.host,timeout=30);c.request("HEAD",s.path);s.L=int(c.getresponse().headers["Content-Length"]);c.close()
    def readable(s):return True
    def seekable(s):return True
    def tell(s):return s.p
    def seek(s,o,w=0):s.p=o if w==0 else (s.p+o if w==1 else s.L+o);return s.p
    def rng(s,a,b):
        for k in range(5):
            try:
                if s.k is None:s.k=http.client.HTTPConnection(s.host,timeout=30)
                s.k.request("GET",s.path,headers={"Range":f"bytes={a}-{b-1}"});r=s.k.getresponse();d=r.read()
                if r.status!=206 or len(d)!=b-a:raise IOError(r.status)
                s.got+=len(d);s.req+=1;return d
            except Exception:
                s.k=None
                if k==4:raise
    def readinto(s,m):
        n=min(len(m),s.L-s.p)
        if n<=0:return 0
        i0=s.p//s.bs;i1=(s.p+n-1)//s.bs
        miss=[i for i in range(i0,i1+1) if i not in s.c]
        got={i:s.c[i] for i in range(i0,i1+1) if i in s.c}
        if miss:
            a=miss[0]*s.bs;d=s.rng(a,min((miss[-1]+1)*s.bs,s.L))
            for i in range(miss[0],miss[-1]+1):got[i]=d[i*s.bs-a:(i+1)*s.bs-a];s.c[i]=got[i]
            while len(s.c)>s.n:s.c.popitem(last=False)
        out=b"".join(got[i] for i in range(i0,i1+1));o=s.p-i0*s.bs;m[:n]=out[o:o+n];s.p+=n;return n
