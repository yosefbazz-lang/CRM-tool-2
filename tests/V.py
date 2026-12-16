import json,re,hashlib
class V:
    def __init__(s,path): s.h=open(path,encoding='utf-8').read()
    def rep(s,a,b,n=1):
        c=s.h.count(a); assert c==n,(a[:80],c); s.h=s.h.replace(a,b)
    def head(s): return s.h[:s.h.index('-->')+3]
    def src0(s,h=None):
        h=h or s.h; i=h.index('const SRC0=')+len('const SRC0='); j=h.index('+document.documentElement.outerHTML',i); return i,j
    def rebuild(s):
        enc=json.dumps(s.head(),ensure_ascii=False).replace('<','\\u003c')
        i,j=s.src0(); s.h=s.h[:i]+enc+s.h[j:]
    def save(s,path): s.rebuild(); open(path,'w',encoding='utf-8').write(s.h); return hashlib.sha256(s.h.encode()).hexdigest()
if __name__=='__main__':
    v=V('v171.html'); i,j=v.src0(); old=v.h[i:j]
    enc=json.dumps(v.head(),ensure_ascii=False).replace('<','\\u003c'); print(old==enc, len(old), len(enc))
    print(v.h.index('</style>'), v.h.index('IMP-233 (TSK-12)'))
