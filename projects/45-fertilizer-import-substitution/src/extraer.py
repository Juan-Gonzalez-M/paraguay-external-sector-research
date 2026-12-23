#!/usr/bin/env python3
"""Extrae tres HS6 por referencia; nunca modifica fuentes ni sobrescribe corridas."""
import argparse, collections, csv, gzip, hashlib, json, re, resource, sys, time
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
ROOT = PROJECT  # repository port: paths are relative to the project folder
SOURCE = PROJECT/'data/download'
INVENTORY = SOURCE/'dna_inventory_2015_2024.csv'
PRODUCTS = {'310210':'Urea', '310420':'Cloruro de potasio', '310530':'Fosfato diamónico'}
MONTHS = {s:i+1 for i,s in enumerate('ENERO FEBRERO MARZO ABRIL MAYO JUNIO JULIO AGOSTO SETIEMBRE OCTUBRE NOVIEMBRE DICIEMBRE'.split())}
MONTHS['SEPTIEMBRE']=9

def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda:f.read(2**20),b''): h.update(b)
    return h.hexdigest()

def hs6(s):
    m=re.fullmatch(r'(\d{4})\.(\d{2})\..+',s.strip())
    if m:return ''.join(m.groups())
    return s.strip()[:6] if re.fullmatch(r'\d{6,12}',s.strip()) else None

def decimal(s):
    from decimal import Decimal
    s=s.strip()
    if not re.fullmatch(r'-?(?:(?:\d+|\d{1,3}(?:\.\d{3})+)(?:,\d+)?|,\d+)',s):
        raise ValueError('número fuera de gramática: '+repr(s))
    return Decimal(s.replace('.','').replace(',','.'))

def dumpcsv(path,rows):
    if not rows:return
    with path.open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--salida',type=Path,required=True);args=ap.parse_args()
    out=args.salida;out.mkdir(parents=True,exist_ok=False);start=time.monotonic()
    inv=list(csv.DictReader(INVENTORY.open()));chosen=[x for x in inv if 2015<=int(x['path'].split('/')[2])<=2024]
    assert len(chosen)==120
    keys=[tuple(x['path'].split('/')[2:4]) for x in chosen];assert len(set(keys))==120
    counts=[];headers=[];inputs=[]
    fields=['archivo','sha256_gz','fila_csv','linea_fisica_inicio','linea_fisica_fin','anio_archivo','mes_archivo','hs6','operacion','destinacion','regimen','origen','procedencia','posicion','despacho','item','anio_publicado','mes_publicado','kg_original','fob_original','kg','fob','clasificacion','raw_json']
    with (out/'filas_seleccionadas.csv').open('w',newline='',encoding='utf8') as dest:
        writer=csv.DictWriter(dest,fieldnames=fields,lineterminator='\n');writer.writeheader()
        for ix,x in enumerate(chosen,1):
            p=SOURCE/x['path'];assert p.exists() and not(getattr(p.stat(),'st_flags',0) & 0x40000000),str(p)
            h=sha(p)  # port: gz bytes are not reproducible; identity is the plain-text SHA-256 checked below
            year=int(x['path'].split('/')[2]);month=MONTHS[x['path'].split('/')[3]]
            c=collections.Counter();plain=hashlib.sha256();physical=[0];prior=0
            with gzip.open(p,'rb') as g:
                def lines():
                    for b in g:
                        physical[0]+=1;plain.update(b)
                        if b'\x00' in b:c['lineas_nul']+=1;continue
                        yield b.decode('latin1')
                reader=csv.reader(lines(),strict=True);head=next(reader);prior=physical[0]
                cols={s.strip():i for i,s in enumerate(head)}
                yearname=next(s for s in cols if re.fullmatch(r'A.{1,2}O',s))
                required=['OPERACION','DESTINACION','REGIMEN','PAIS ORIGEN','PAIS PROCEDENCIA/DESTINO','POSICION','KILO NETO','FOB DOLAR','DESPACHO CIFRADO','ITEM','MES']
                assert all(k in cols for k in required),(p,head)
                headers.append({'archivo':str(p.relative_to(ROOT)),'columnas':head})
                for ordinal,r in enumerate(reader,2):
                    first,last=prior+1,physical[0];prior=last;c['registros']+=1
                    if len(r)!=len(head):c['rechazo_estructura']+=1;continue
                    v=lambda k:r[cols[k]]
                    code=hs6(v('POSICION'))
                    if code is None:c['rechazo_posicion']+=1;continue
                    if code not in PRODUCTS:c['fuera_productos']+=1;continue
                    c['seleccionadas']+=1;kg=fob=None
                    if v('OPERACION')!='IMPORTACION':reason='excluida_operacion'
                    elif v('DESTINACION') not in ('IC04','IC09'):reason='excluida_destinacion'
                    elif not v('PAIS ORIGEN').strip():reason='rechazo_origen'
                    elif v(yearname).strip()!=str(year) or MONTHS.get(v('MES').strip())!=month:reason='rechazo_periodo'
                    else:
                        try:
                            kg=decimal(v('KILO NETO'));fob=decimal(v('FOB DOLAR'))
                            reason='admitida' if kg>0 and fob>=0 else 'rechazo_signo'
                        except ValueError:reason='rechazo_numero'
                    c[reason]+=1
                    writer.writerow(dict(archivo=str(p.relative_to(ROOT)),sha256_gz=h,fila_csv=ordinal,linea_fisica_inicio=first,linea_fisica_fin=last,anio_archivo=year,mes_archivo=month,hs6=code,operacion=v('OPERACION'),destinacion=v('DESTINACION'),regimen=v('REGIMEN'),origen=v('PAIS ORIGEN'),procedencia=v('PAIS PROCEDENCIA/DESTINO'),posicion=v('POSICION'),despacho=v('DESPACHO CIFRADO'),item=v('ITEM'),anio_publicado=v(yearname),mes_publicado=v('MES'),kg_original=v('KILO NETO'),fob_original=v('FOB DOLAR'),kg='' if kg is None else str(kg),fob='' if fob is None else str(fob),clasificacion=reason,raw_json=json.dumps(dict(zip(head,r)),ensure_ascii=False)))
            assert plain.hexdigest()==x['sha256'],('hash_descomprimido',p)
            assert c['registros']==sum(c[k] for k in ['rechazo_estructura','rechazo_posicion','fuera_productos','seleccionadas'])
            row=dict(archivo=str(p.relative_to(ROOT)),anio=year,mes=month,sha256_gz=h,sha256_original=plain.hexdigest(),lineas_fisicas=physical[0])
            for key in ['registros','lineas_nul','rechazo_estructura','rechazo_posicion','fuera_productos','seleccionadas','excluida_operacion','excluida_destinacion','rechazo_origen','rechazo_periodo','rechazo_numero','rechazo_signo','admitida']:row[key]=c[key]
            counts.append(row);inputs.append({**x,'ruta_actual':str(p.relative_to(ROOT))})
            print(f'{ix}/120 {year}-{month:02d}: registros={c["registros"]}, seleccionadas={c["seleccionadas"]}',flush=True)
    dumpcsv(out/'contabilidad_archivos.csv',counts);dumpcsv(out/'fuentes.csv',inputs)
    (out/'encabezados.json').write_text(json.dumps(headers,ensure_ascii=False,indent=2)+'\n')
    report={'estado':'extraido','segundos':time.monotonic()-start,'rss_max_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'hebras':1,'python':sys.version,'duckdb':'no_abierta','inventario_sha256':sha(INVENTORY),'contrato_sha256':sha(PROJECT/'docs/es/CONTRATO.md'),'codigo_sha256':sha(Path(__file__)),'archivos':len(counts),'registros':sum(r['registros'] for r in counts),'seleccionadas':sum(r['seleccionadas'] for r in counts),'outputs_sha256':{p.name:sha(p) for p in out.iterdir() if p.is_file()}}
    (out/'EXTRACCION.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps(report,ensure_ascii=False),flush=True)

if __name__=='__main__':main()
