"""Identidad de valor unitario por origen × posición nacional, sin imputar precios."""
import argparse, csv, hashlib, json
from collections import defaultdict
from decimal import Decimal as D
from pathlib import Path
def read(p):
    with p.open(newline='') as f:return list(csv.DictReader(f))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    ap=argparse.ArgumentParser();ap.add_argument('analisis',type=Path);ap.add_argument('salida',type=Path);a=ap.parse_args();a.salida.mkdir(parents=True,exist_ok=False)
    data=read(a.analisis/'composicion_posicion.csv');events=read(a.analisis/'episodios.csv');out=[]
    for e in events:
        hs,y=e['hs6'],int(e['anio']);before=defaultdict(lambda:[D(0),D(0)]);now=defaultdict(lambda:[D(0),D(0)])
        for r in data:
            if r['poblacion']!='IC04' or r['hs6']!=hs:continue
            yr=int(r['anio']);k=(r['origen'],r['posicion'])
            if yr in (y-2,y-1):before[k][0]+=D(r['kg'])/2;before[k][1]+=D(r['fob'])/2
            elif yr==y:now[k][0]+=D(r['kg']);now[k][1]+=D(r['fob'])
        qb=sum(v[0] for v in before.values());qt=sum(v[0] for v in now.values());uvb=sum(v[1] for v in before.values())/qb;uvt=sum(v[1] for v in now.values())/qt
        common=before.keys()&now.keys();entry=now.keys()-before.keys();exit_=before.keys()-now.keys();within=comp=D(0)
        for k in common:
            sb=before[k][0]/qb;st=now[k][0]/qt;ub=before[k][1]/before[k][0];ut=now[k][1]/now[k][0]
            within+=(ut-ub)*(sb+st)/2;comp+=(st-sb)*(ub+ut)/2
        en=sum((now[k][1]/qt for k in entry),D(0));ex=-sum((before[k][1]/qb for k in exit_),D(0));res=uvt-uvb-within-comp-en-ex
        assert abs(res)<D('1e-20')
        out.append(dict(hs6=hs,producto=e['producto'],anio=y,vu_previo=uvb,vu_actual=uvt,cambio_vu_usd_kg=uvt-uvb,dentro_grupos=within,composicion_comunes=comp,entrada_grupos=en,salida_grupos=ex,residuo=res,grupos_comunes=len(common),grupos_entrada=len(entry),grupos_salida=len(exit_)))
    with (a.salida/'descomposicion_valor_unitario.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(out[0]),lineterminator='\n');w.writeheader();w.writerows(out)
    report={'estado':'PASS','episodios':len(out),'metodo':'identidad simétrica por origen y posición nacional; entrada/salida separadas; no precios constantes ni imputados','fuentes_sha256':{str(p):sha(p) for p in [a.analisis/'composicion_posicion.csv',a.analisis/'episodios.csv',Path(__file__)]},'output_sha256':sha(a.salida/'descomposicion_valor_unitario.csv')}
    (a.salida/'VERIFICACION.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps(report,ensure_ascii=False))
if __name__=='__main__':main()
