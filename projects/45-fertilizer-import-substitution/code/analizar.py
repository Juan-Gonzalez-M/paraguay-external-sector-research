#!/usr/bin/env python3
"""Concentración y sustitución contable; no estima shocks causales."""
import os
for key in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS']:os.environ[key]='1'
import argparse, hashlib, json, resource, time
from pathlib import Path
import numpy as np
import pandas as pd
from extraer import PROJECT, PRODUCTS, sha

def save(out,name,data,columns=None):
    frame=data if isinstance(data,pd.DataFrame) else pd.DataFrame(data,columns=columns)
    frame.to_csv(out/name,index=False,float_format='%.12g',lineterminator='\n')

def candidate_table(annual,valid,pop,lead=.5,drop=.3,window=2):
    result=[]
    for hs in PRODUCTS:
        tab=annual[(annual.hs6==hs)&(annual.poblacion==pop)]
        for year in range(2017,2025):
            baseyears=list(range(year-window,year));checkyears=baseyears+[year]
            z={'poblacion':pop,'hs6':hs,'producto':PRODUCTS[hs],'anio':year,'umbral_lider':lead,'umbral_caida':drop,'ventana':window,'episodio':False}
            if not all(valid[(pop,hs,y)] for y in checkyears):
                z['estado']='soporte_bloqueado';result.append(z);continue
            before=tab[tab.anio.isin(baseyears)].groupby('origen')[['kg','fob']].sum()/window
            now=tab[tab.anio==year].set_index('origen')[['kg','fob']]
            maximum=before.kg.max();leaders=before.index[before.kg==maximum].tolist()
            if len(leaders)!=1:z['estado']='empate_lider';result.append(z);continue
            leader=leaders[0];total=before.kg.sum();total_now=now.kg.sum();q=now.loc[leader,'kg'] if leader in now.index else 0.
            loss=maximum-q;other_before=total-maximum;other_now=total_now-q;gain=other_now-other_before
            share=maximum/total;decline=loss/maximum
            episode=bool(share>=lead and decline>=drop)
            z.update(estado='episodio' if episode else 'no_cumple_regla',episodio=episode,lider=leader,cuota_lider_previa=share,caida_lider=decline,kg_total_previo=total,kg_total_actual=total_now,kg_lider_previo=maximum,kg_lider_actual=q,registros_lider_actual=bool(leader in now.index),perdida_lider_kg=loss,ganancia_otros_kg=gain,sustitucion=gain/loss if loss>0 else np.nan,cambio_total=total_now/total-1,hhi_previo=float(((before.kg/total)**2).sum()),hhi_actual=float(((now.kg/total_now)**2).sum()),vu_previo=before.fob.sum()/total,vu_actual=now.fob.sum()/total_now)
            z['cambio_vu']=z['vu_actual']/z['vu_previo']-1 if z['vu_previo']>0 else np.nan
            z['seguimiento_estado']='disponible' if year<2024 and valid[(pop,hs,year+1)] else 'censurado_o_bloqueado'
            if z['seguimiento_estado']=='disponible':
                after=tab[tab.anio==year+1].set_index('origen');qa=after.loc[leader,'kg'] if leader in after.index else 0.
                z['cambio_total_t1']=after.kg.sum()/total-1;z['kg_lider_t1']=qa
            result.append(z)
    return pd.DataFrame(result)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--extraccion',type=Path,required=True);ap.add_argument('--salida',type=Path,required=True);args=ap.parse_args()
    args.extraccion=args.extraccion.resolve()
    out=args.salida;out.mkdir(parents=True,exist_ok=False);start=time.monotonic()
    raw=pd.read_csv(args.extraccion/'filas_seleccionadas.csv',dtype=str,keep_default_na=False)
    mapping=pd.read_csv(PROJECT/'data/ASIGNACION_ORIGEN.csv',dtype=str,keep_default_na=False)
    assert not mapping.origen_original.duplicated().any()
    m=mapping.set_index('origen_original').iso_alpha2
    targeted=(raw.operacion=='IMPORTACION')&raw.destinacion.isin(['IC04','IC09'])
    assert raw.loc[targeted,'origen'].isin(m.index).all()
    raw['origen_original']=raw.origen
    raw.loc[targeted,'origen']=raw.loc[targeted,'origen'].map(m)
    audit=pd.read_csv(args.extraccion/'contabilidad_archivos.csv');manifest=json.loads((args.extraccion/'EXTRACCION.json').read_text())
    for name,h in manifest['outputs_sha256'].items():assert sha(args.extraccion/name)==h
    raw['anio']=raw.anio_archivo.astype(int);raw['mes']=raw.mes_archivo.astype(int)
    raw['kg']=pd.to_numeric(raw.kg,errors='coerce');raw['fob']=pd.to_numeric(raw.fob,errors='coerce')
    # Exact label and original regime remain intact. No origin-name harmonization.
    save(out,'contabilidad_seleccion.csv',raw.groupby(['anio','hs6','operacion','destinacion','clasificacion'],dropna=False).size().reset_index(name='filas'))
    save(out,'etiquetas_origen.csv',raw.groupby(['origen_original','origen','procedencia'],dropna=False).size().reset_index(name='filas'))
    frames=[];support=[];collisions=[];monthly=[];positions=[];valid={}
    for pop,codes in [('IC04', ['IC04']),('IC04_IC09',['IC04','IC09'])]:
        selected=raw[(raw.operacion=='IMPORTACION')&raw.destinacion.isin(codes)].copy()
        duplicate=selected.duplicated(['despacho','item'],keep=False)
        if duplicate.any():collisions.append(selected.loc[duplicate].assign(poblacion=pop))
        for hs in PRODUCTS:
            for year in range(2015,2025):
                a=audit[audit.anio==year];r=selected[(selected.hs6==hs)&(selected.anio==year)];d=selected.loc[duplicate];d=d[(d.hs6==hs)&(d.anio==year)]
                reasons=[]
                if len(a)!=12 or set(a.mes)!=set(range(1,13)):reasons.append('archivos_incompletos')
                if a[['lineas_nul','rechazo_estructura','rechazo_posicion']].to_numpy().sum():reasons.append('filas_no_clasificables')
                if (r.clasificacion!='admitida').any():reasons.append('rechazos_producto')
                if len(d):reasons.append('colision_despacho_item')
                if not(r.kg.sum()>0):reasons.append('sin_cantidad_positiva')
                valid[(pop,hs,year)]=not reasons
                support.append(dict(poblacion=pop,hs6=hs,anio=year,archivos=len(a),filas=len(r),meses_con_registros=r.mes.nunique(),rechazos=int((r.clasificacion!='admitida').sum()),filas_colision=len(d),admisible=not reasons,motivos=';'.join(reasons)))
        admitted=selected[selected.clasificacion=='admitida']
        agg=admitted.groupby(['hs6','anio','origen'],dropna=False).agg(kg=('kg','sum'),fob=('fob','sum'),filas=('kg','size')).reset_index().assign(poblacion=pop)
        frames.append(agg)
        monthly.append(admitted.groupby(['hs6','anio','mes','origen'],dropna=False).agg(kg=('kg','sum'),fob=('fob','sum'),filas=('kg','size')).reset_index().assign(poblacion=pop))
        positions.append(admitted.groupby(['hs6','anio','posicion','origen']).agg(kg=('kg','sum'),fob=('fob','sum'),filas=('kg','size')).reset_index().assign(poblacion=pop))
    annual=pd.concat(frames,ignore_index=True);save(out,'anual_origen.csv',annual);save(out,'mensual_origen.csv',pd.concat(monthly));save(out,'composicion_posicion.csv',pd.concat(positions));save(out,'soporte.csv',support)
    save(out,'colisiones.csv',pd.concat(collisions) if collisions else pd.DataFrame(columns=['poblacion','archivo','fila_csv','despacho','item']))
    concentration=[]
    for (pop,hs,year),t in annual.groupby(['poblacion','hs6','anio']):
        q=t.kg/t.kg.sum();v=t.fob/t.fob.sum();leader=t.loc[t.kg.idxmax(),'origen']
        concentration.append(dict(poblacion=pop,hs6=hs,producto=PRODUCTS[hs],anio=year,admisible=valid[(pop,hs,year)],kg=t.kg.sum(),fob=t.fob.sum(),valor_unitario=t.fob.sum()/t.kg.sum(),hhi_kg=(q*q).sum(),hhi_fob=(v*v).sum(),cuota_maxima=q.max(),lider=leader,origenes=t.origen.nunique()))
    conc=pd.DataFrame(concentration);save(out,'concentracion.csv',conc)
    candidates=candidate_table(annual,valid,'IC04');save(out,'candidatos.csv',candidates)
    episodes=candidates[candidates.episodio].copy();episodes['no_superpuesto']=False
    for hs in PRODUCTS:
        last=0
        for i,row in episodes[episodes.hs6==hs].sort_values('anio').iterrows():
            if row.anio-last>=3:episodes.loc[i,'no_superpuesto']=True;last=row.anio
    save(out,'episodios.csv',episodes)
    configs=[('principal','IC04',.5,.3,2),('caida20','IC04',.5,.2,2),('caida40','IC04',.5,.4,2),('lider40','IC04',.4,.3,2),('lider60','IC04',.6,.3,2),('referencia_1anio','IC04',.5,.3,1),('poblacion_IC04_IC09','IC04_IC09',.5,.3,2)]
    sens=[];allc=[]
    for name,pop,l,d,w in configs:
        c=candidate_table(annual,valid,pop,l,d,w);c['variante']=name;allc.append(c);e=c[c.episodio]
        sens.append(dict(variante=name,candidatos=len(c),admisibles=int((c.estado!='soporte_bloqueado').sum()),episodios=len(e),compensacion_completa=int((e.sustitucion>=1).sum()) if len(e) else 0,mediana_sustitucion=e.sustitucion.median() if len(e) else np.nan))
    save(out,'sensibilidades.csv',sens);save(out,'candidatos_sensibilidades.csv',pd.concat(allc,ignore_index=True))
    os.environ['MPLCONFIGDIR']=str(out/'matplotlib_cache')
    os.environ['XDG_CACHE_HOME']=str(out/'cache')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False})
    fig,axes=plt.subplots(1,2,figsize=(12,4.8),gridspec_kw={'width_ratios':[1,1.35]})
    for hs in PRODUCTS:
        t=conc[(conc.hs6==hs)&(conc.poblacion=='IC04')].copy();t.loc[~t.admisible,'hhi_kg']=np.nan;axes[0].plot(t.anio,t.hhi_kg,marker='o',ms=4,label=PRODUCTS[hs])
    axes[0].set(title='Concentración por país de origen',ylabel='HHI de kilos registrados (0–1)',xlabel='Año');axes[0].set_ylim(0,1);axes[0].legend(frameon=False,fontsize=8)
    if len(episodes):
        e=episodes.sort_values(['hs6','anio']);x=np.arange(len(e));axes[1].barh(x,e.sustitucion,color=['#167d8d' if z>=1 else '#b26a30' for z in e.sustitucion]);axes[1].set_yticks(x,[f'{r.producto} {r.anio}\n{r.lider}' for r in e.itertuples()],fontsize=8);axes[1].axvline(1,color='#243e53',ls='--',lw=1);axes[1].axvline(0,color='grey',lw=.6);axes[1].invert_yaxis();axes[1].set_xlabel('Aumento de otros / caída del líder (sin truncar)')
    else:axes[1].text(.5,.5,'No hay episodios admisibles',ha='center',va='center',transform=axes[1].transAxes)
    axes[1].set_title('Sustitución contable en todos los episodios')
    fig.suptitle('Tres fertilizantes • declaraciones IC04 • 2015–2024',fontsize=14,fontweight='bold')
    fig.text(.01,.015,'Referencia: media de dos años previos; líder ≥50%; caída ≥30%. No son shocks exógenos ni consumo nacional.',fontsize=9,color='#4b5965')
    fig.tight_layout(rect=(0,.06,1,.93));fig.savefig(out/'concentracion_sustitucion.png',dpi=180);plt.close(fig)
    report={'estado':'ejecutado','extraccion':str(args.extraccion.resolve().relative_to(PROJECT)),'segundos':time.monotonic()-start,'rss_max_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'hebras':1,'producto_anios_admisibles_IC04':sum(v for (p,h,y),v in valid.items() if p=='IC04'),'episodios':len(episodes),'episodios_no_superpuestos':int(episodes.no_superpuesto.sum()),'compensacion_completa':int((episodes.sustitucion>=1).sum()) if len(episodes) else 0,'fuentes_sha256':{str(p.relative_to(PROJECT)):sha(p) for p in [args.extraccion/'filas_seleccionadas.csv',args.extraccion/'contabilidad_archivos.csv',PROJECT/'docs/es/CONTRATO.md',PROJECT/'docs/es/ADENDA_ORIGEN.md',PROJECT/'docs/es/INCIDENCIAS.md',PROJECT/'data/ASIGNACION_ORIGEN.csv',Path(__file__),PROJECT/'code/extraer.py']},'outputs_sha256':{p.name:sha(p) for p in out.iterdir() if p.is_file()}}
    (out/'EJECUCION.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
