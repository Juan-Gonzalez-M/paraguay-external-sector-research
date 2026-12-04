#!/usr/bin/env python3
"""Contraste con Decimal/csv, sin importar funciones de extracción o análisis.

Implementación separada por el mismo autor: no es una revisión independiente.
"""
import argparse, collections, csv, gzip, hashlib, json, math, re
from decimal import Decimal as D
from pathlib import Path

PROJECT=Path(__file__).resolve().parents[1]
ROOT=PROJECT  # repository port: paths are relative to the project folder
def read(p):
    with p.open(newline='',encoding='utf8') as f:return list(csv.DictReader(f))
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(2**20),b''):h.update(b)
    return h.hexdigest()
def number(s):return D(s.replace('.','').replace(',','.'))
def main():
    ap=argparse.ArgumentParser();ap.add_argument('analisis',type=Path);args=ap.parse_args();out=args.analisis.resolve()
    report=json.loads((out/'EJECUCION.json').read_text());ext=PROJECT/report['extraccion'];rows=read(ext/'filas_seleccionadas.csv');audit=read(ext/'contabilidad_archivos.csv')
    checks=collections.Counter()
    def ck(condition,label):
        assert condition,label;checks[label]+=1
    def near(a,b,label):ck(math.isclose(float(a),float(b),rel_tol=2e-10,abs_tol=1e-8),label)
    # Author's assignment (versioned) and the M49 correspondence built at run time by download_m49.py
    # from the UN page verified by hash (neither the page nor the M49 names and codes are versioned).
    mapping=read(PROJECT/'data/ASIGNACION_ORIGEN.csv');by_label={r['origen_original']:r for r in mapping}
    ck(len(mapping)==len(by_label),'etiquetas_mapeo_unicas')
    built={r['origen_original']:r for r in read(PROJECT/'data/download/m49/CORRESPONDENCIA_ORIGEN.csv')}
    assert set(built)==set(by_label),'correspondencia_completa'  # plain asserts: the published count of checks is unchanged
    import pandas as pd
    evidence=PROJECT/'data/download/m49'/(mapping[0]['sha256_evidencia']+'.html');un=pd.read_html(evidence)[0].set_index('ISO-alpha2 Code')
    ck(sha(evidence)==mapping[0]['sha256_evidencia'],'hash_m49')
    for m in mapping:
        assert m['sha256_evidencia']==mapping[0]['sha256_evidencia'],'hash_m49_unico'
        ck(m['iso_alpha2'] in un.index,'codigo_m49')
        assert built[m['origen_original']]['iso_alpha2']==m['iso_alpha2'],'identidad_iso'
        ck(int(built[m['origen_original']]['m49'])==int(un.loc[m['iso_alpha2'],'M49 Code']),'identidad_m49')
        prefix=re.fullmatch(r'([A-Z]{2}) - (.+)',m['origen_original'])
        if prefix:ck(prefix.group(1)==m['iso_alpha2'],'prefijo_publicado')
    for r in rows:
        if r['operacion']=='IMPORTACION' and r['destinacion'] in ('IC04','IC09'):
            ck(r['origen'] in by_label,'cobertura_mapeo');r['origen_original']=r['origen'];r['origen']=by_label[r['origen']]['iso_alpha2']
    for name,h in report['outputs_sha256'].items():ck(sha(out/name)==h,'hash_producto')
    for name,h in report['fuentes_sha256'].items():ck(sha(PROJECT/name)==h,'hash_dependencia')
    ck(len(audit)==120,'120_archivos');ck(len({(x['anio'],x['mes']) for x in audit})==120,'meses_unicos')
    for a in audit:
        ck(sha(ROOT/a['archivo'])==a['sha256_gz'],'hash_fuente_original')
        ck(int(a['registros'])==sum(int(a[k]) for k in ['seleccionadas','fuera_productos','rechazo_posicion','rechazo_estructura']),'contabilidad_total')
        selected=[r for r in rows if r['archivo']==a['archivo']]
        ck(len(selected)==int(a['seleccionadas']),'contabilidad_seleccionadas')
        for reason in {r['clasificacion'] for r in selected}:ck(sum(r['clasificacion']==reason for r in selected)==int(a[reason]),'contabilidad_clasificacion')
    ck(len({(r['archivo'],r['fila_csv']) for r in rows})==len(rows),'coordenadas_unicas')
    # Exact source-coordinate re-read: first example per product, a rejected row,
    # the first row of a repeated declaration/item key, and first example of 2024.
    # No copied workbook evidence.
    sample=[];keys=collections.Counter((r['despacho'],r['item']) for r in rows)
    for hs in ['310210','310420','310530']:sample.append(next(r for r in rows if r['hs6']==hs and r['clasificacion']=='admitida'))
    sample.extend(r for r in rows if r['clasificacion'].startswith('rechazo'))
    sample.append(next(r for r in rows if keys[(r['despacho'],r['item'])]>1))
    sample.append(next(r for r in rows if r['anio_archivo']=='2024' and r['clasificacion']=='admitida'))
    for file in {r['archivo'] for r in sample}:
        want={int(r['fila_csv']):r for r in sample if r['archivo']==file}
        with gzip.open(ROOT/file,'rt',encoding='latin1',newline='') as f:
            rd=csv.reader(f);head=next(rd)
            for idx,r in enumerate(rd,2):
                if idx in want:ck(dict(zip(head,r))==json.loads(want[idx]['raw_json']),'coordenada_csv_original')
                if idx>=max(want):break
    qty=collections.defaultdict(D);value=collections.defaultdict(D);count=collections.Counter();valid={}
    for pop,codes in [('IC04',{'IC04'}),('IC04_IC09',{'IC04','IC09'})]:
        selected=[r for r in rows if r['operacion']=='IMPORTACION' and r['destinacion'] in codes]
        ids=collections.Counter((r['despacho'],r['item']) for r in selected)
        for r in selected:
            raw=json.loads(r['raw_json']);kg=number(raw['KILO NETO']);fob=number(raw['FOB DOLAR'])
            ck((r['clasificacion']=='admitida')==(kg>0 and fob>=0),'admisibilidad_numerica')
            if r['clasificacion']=='admitida':
                near(kg,r['kg'],'cantidad_original');near(fob,r['fob'],'valor_original')
                key=(pop,r['hs6'],int(r['anio_archivo']),r['origen']);qty[key]+=kg;value[key]+=fob;count[key]+=1
        for hs in ['310210','310420','310530']:
            for y in range(2015,2025):
                rr=[r for r in selected if r['hs6']==hs and int(r['anio_archivo'])==y];aa=[a for a in audit if int(a['anio'])==y]
                valid[(pop,hs,y)]=len(aa)==12 and not any(int(a[k]) for a in aa for k in ['lineas_nul','rechazo_estructura','rechazo_posicion']) and all(r['clasificacion']=='admitida' and ids[(r['despacho'],r['item'])]==1 for r in rr) and sum(q for (p,h,t,o),q in qty.items() if (p,h,t)==(pop,hs,y))>0
    for r in read(out/'soporte.csv'):ck(valid[(r['poblacion'],r['hs6'],int(r['anio']))]==(r['admisible']=='True'),'soporte_reconstruido')
    annual=read(out/'anual_origen.csv');ck(len(annual)==len(qty),'grano_anual')
    for r in annual:
        k=(r['poblacion'],r['hs6'],int(r['anio']),r['origen']);near(qty[k],r['kg'],'suma_decimal_kg');near(value[k],r['fob'],'suma_decimal_fob');ck(count[k]==int(r['filas']),'recuento_filas')
    for r in read(out/'concentracion.csv'):
        k=(r['poblacion'],r['hs6'],int(r['anio']));q=[v for key,v in qty.items() if key[:3]==k];total=sum(q);near(sum((x/total)**2 for x in q),r['hhi_kg'],'hhi_reconstruido');near(max(q)/total,r['cuota_maxima'],'cuota_reconstruida')
    all_candidates=read(out/'candidatos_sensibilidades.csv');expected_events=set()
    for r in all_candidates:
        pop,hs,y=r['poblacion'],r['hs6'],int(r['anio']);w=int(r['ventana']);years=list(range(y-w,y))
        ready=all(valid[(pop,hs,t)] for t in years+[y]);ck((r['estado']!='soporte_bloqueado')==ready,'soporte_candidatos')
        if not ready:continue
        previous=collections.defaultdict(D)
        for (p,h,t,o),q in qty.items():
            if (p,h)==(pop,hs) and t in years:previous[o]+=q/D(w)
        leader=max(previous,key=previous.get);total=sum(previous.values());before=previous[leader];qnow=qty.get((pop,hs,y,leader),D(0));now=sum(q for (p,h,t,o),q in qty.items() if (p,h,t)==(pop,hs,y))
        share=before/total;decline=(before-qnow)/before;event=share>=D(r['umbral_lider']) and decline>=D(r['umbral_caida']);ck(event==(r['episodio']=='True'),'seleccion_episodio');ck(leader==r['lider'],'lider_previo')
        near(total,r['kg_total_previo'],'referencia');near(share,r['cuota_lider_previa'],'cuota_previa');near(decline,r['caida_lider'],'caida_lider')
        if before>qnow:near((now-qnow-(total-before))/(before-qnow),r['sustitucion'],'sustitucion_reconstruida')
        near(now/total-1,r['cambio_total'],'cambio_total')
        if event and r['variante']=='principal':expected_events.add((hs,y))
    episodes=read(out/'episodios.csv');ck({(r['hs6'],int(r['anio'])) for r in episodes}==expected_events,'todos_episodios')
    for hs in ['310210','310420','310530']:
        last=0
        for r in sorted((r for r in episodes if r['hs6']==hs),key=lambda x:int(x['anio'])):
            retained=int(r['anio'])-last>=3;ck(retained==(r['no_superpuesto']=='True'),'regla_no_superposicion')
            if retained:last=int(r['anio'])
    # Release manifest: the published CSVs in results/ must match results/SHA256SUMS (asserted,
    # kept outside the 'controles' count). Byte identity of this run with them is only reported.
    published={}
    for line in (PROJECT/'results/SHA256SUMS').read_text().splitlines():
        h,name=line.split(None,1);name=name.lstrip('*');published[name]=h
        assert sha(PROJECT/'results'/name)==h,'sha256sums_publicado '+name
    assert published,'sha256sums_vacio'
    # the manifest must list exactly the 12 published CSVs (no missing, no extra file)
    from check_release import EXPECTED
    assert set(published)==EXPECTED,'sha256sums_conjunto '+str(sorted(set(published)^EXPECTED))
    identical={name:sha(out/name)==h for name,h in sorted(published.items()) if (out/name).is_file()}
    result={'estado':'PASS','controles':sum(checks.values()),'detalle':dict(checks),'sha256sums_publicados':len(published),'identico_a_publicado':identical,'fuentes_releidas':len({r['archivo'] for r in sample}),'coordenadas_releidas':len(sample),'metodo':'csv/Decimal desde campos originales; sin importar cálculo del autor; mismo autor, no revisión externa','codigo_sha256':sha(Path(__file__)),'ejecucion_sha256':sha(out/'EJECUCION.json')}
    (out/'VERIFICACION.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
