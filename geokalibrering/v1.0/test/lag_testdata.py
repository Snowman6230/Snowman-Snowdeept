# Lagar syntetiske Base-rådatafiler (RTCM3) frå RINEX-testdata – berre til testing av GEO-kalibreringa.
import sys, pyrtklib5 as p
def enc(obsf, navf, out, staid, start_h=None):
    obs=p.obs_t(); nav=p.nav_t(); sta=p.sta_t()
    p.readrnx(obsf,1,'',obs,nav,sta)
    p.readrnx(navf,0,'',p.obs_t(),nav,p.sta_t())
    p.sortobs(obs)
    print(obsf,'obs n',obs.n,'eph',nav.n,'pos',list(sta.pos)[:3])
    r=p.rtcm_t(); p.init_rtcm(r); r.staid=staid
    r.sta.pos[0],r.sta.pos[1],r.sta.pos[2]=sta.pos[0],sta.pos[1],sta.pos[2]
    for k in range(3): r.sta.del_[k] if hasattr(r.sta,'del_') else None
    SH=1024*7*86400.0
    best={}
    for k in range(nav.n):
        e=nav.eph[k]
        if e.sat in best: continue
        e.toe=p.timeadd(e.toe,SH); e.toc=p.timeadd(e.toc,SH); e.ttr=p.timeadd(e.ttr,SH); e.week+=1024
        best[e.sat]=e
    for sat,e in best.items(): r.nav.eph[sat-1]=e
    buf=bytearray(); i=0; ep=0
    while i<obs.n:
        t=obs.data[i].time; j=i
        while j<obs.n and abs(p.timediff(obs.data[j].time,t))<1e-3: j+=1
        t=p.timeadd(t,SH); r.time=t; r.obs.n=0
        for k in range(i,j):
            o=obs.data[k]; o.time=t; r.obs.data[r.obs.n]=o; r.obs.n+=1
        def g(typ,sync):
            if p.gen_rtcm3(r,typ,0,sync): buf.extend(bytes(r.buff[q] for q in range(r.nbyte)))
        if ep%10==0:
            g(1006,1)
            for s in best:
                r.ephsat=s; r.ephset=0; g(1019,1)
        g(1074,0)
        ep+=1; i=j
    open(out,'wb').write(buf); print(out,len(buf),'byte',ep,'epokar')
enc(*sys.argv[1:4], int(sys.argv[4]))
