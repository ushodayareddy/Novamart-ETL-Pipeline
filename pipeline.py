import argparse,json,sqlite3,uuid,time
from datetime import datetime,timezone
from pathlib import Path
import pandas as pd
cfg=json.loads(Path('config.json').read_text())
def now(): return datetime.now(timezone.utc).isoformat()
def extract_data(batch,out):
    tables={}
    profile={}
    for name,fields in zip(['customers','products','stores',batch],['customer_id customer_name email city registration_date','product_id product_name category standard_price active_flag','store_id store_name city region','order_id order_date customer_id product_id quantity unit_price discount store_id']):
        d=pd.read_csv(Path(cfg['input'])/(name+'.csv'),dtype=str)
        d.columns=d.columns.str.strip().str.lower()
        for col in d: d[col]=d[col].str.strip().replace('',None)
        profile[name]=dict(rows=len(d),types=d.dtypes.astype(str).to_dict(),nulls=d.isna().sum().to_dict(),duplicates=int(d.duplicated().sum()),sample=d.head(3).to_dict('records'))
        (out/'profile.json').write_text(json.dumps(profile,indent=2))
        missing=set(fields.split())-set(d)
        if missing or d.empty: raise ValueError(f'{name}: empty or missing {sorted(missing)}')
        d=d[fields.split()].copy()
        for c in ['city','category','region']:
            if c in d: d[c]=d[c].str.title()
        tables[name]=d
    return tables,tables.pop(batch)
def validate_data(d,m,out):
    raw=d.copy()
    dup=d.order_id.duplicated() & d.order_id.notna()
    reasons=pd.Series('',index=d.index)
    def check(mask,msg): reasons.loc[mask]+=msg+'|'
    check(d.isna().any(axis=1),'missing')
    check(dup,'duplicate')
    for name,key in zip(m,['customer_id','product_id','store_id']):
        check(~d[key].isin(m[name][key]),'unknown '+key)
    check(d.product_id.isin(m['products'].query("active_flag != '1'").product_id),'inactive')
    d.order_date=pd.to_datetime(d.order_date,format='%Y-%m-%d',errors='coerce').dt.strftime('%Y-%m-%d')
    check(d.order_date.isna(),'date')
    for c in ['quantity','unit_price','discount']:
        d[c]=pd.to_numeric(d[c],errors='coerce').replace([float('inf'),-float('inf')],float('nan'))
    check(~((d.quantity>0)&(d.quantity%1==0)),'quantity')
    check(~(d.unit_price>0),'price')
    check(~d.discount.between(0,(d.quantity*d.unit_price).round(2)),'discount')
    bad=raw[reasons!=''].copy()
    bad['rejection_reason']=reasons.loc[bad.index].str.rstrip('|')
    bad.to_csv(out/'rejected.csv',index=False)
    good=d[reasons==''].copy()
    pd.DataFrame([dict(total=len(d),valid=len(good),rejected=len(bad),duplicates=dup.sum(),missing=raw.isna().any(axis=1).sum(),valid_pct=100*len(good)/len(d))]).to_csv(out/'quality.csv',index=False)
    return good,bad
def transform_data(d,m,out):
    d['quantity']=d.quantity.astype(int)
    d['gross_amount']=(d.quantity*d.unit_price).round(2)
    d['net_sales']=(d.gross_amount-d.discount).round(2)
    full=d
    for table in m.values(): full=full.merge(table,on=table.columns[0],validate='many_to_one')
    full.to_csv(out/'processed.csv',index=False)
    return d
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--batch',default=cfg['batch'])
    parser.add_argument('--mysql',action='store_true')
    parser.add_argument('--interrupt',action='store_true')
    a=parser.parse_args()
    start=time.time()
    rid=uuid.uuid4().hex
    out=Path(cfg['output'])/rid
    out.mkdir(parents=True)
    log=dict(run_id=rid,batch=a.batch,started=now(),ended='',seconds=0,status='running',source_rows=0,valid_rows=0,rejected_rows=0,inserted=0,skipped=0,updated=0,error='')
    db=None
    ready=False
    def sql(q,args=()):
        cur.execute(q.replace('?','%s') if a.mysql else q,args)
        return cur
    def insert(name,values):
        sql('INSERT INTO '+name+' VALUES ('+','.join(['?']*len(values))+')',tuple(values))
    def log_run():
        if log['status']!='running': log.update(ended=now(),seconds=round(time.time()-start,3))
        (out/'summary.json').write_text(json.dumps(log,indent=2))
        if ready:
            sql('UPDATE etl_run_log SET '+','.join(k+'=?' for k in list(log)[1:])+' WHERE run_id=?',(*list(log.values())[1:],rid))
            db.commit()
    def load_data():
        for name,t in masters.items():
            known={x[0] for x in sql('SELECT '+t.columns[0]+' FROM '+name).fetchall()}
            for row in t.itertuples(index=False,name=None):
                if row[0] not in known: insert(name,row)
        for row in bad.to_dict('records'): insert('rejected_records',[rid,row['order_id'],row['rejection_reason'],json.dumps(row)])
        db.commit()
        existing=dict(sql('SELECT order_id,net_sales FROM sales').fetchall())
        for row in good.itertuples():
            if row.order_id in existing:
                if round(float(existing[row.order_id]),2)!=row.net_sales: raise ValueError('total conflict '+row.order_id)
                log['skipped']+=1
                continue
            insert('sales',[row.order_id,row.order_date,row.customer_id,row.product_id,row.store_id,row.quantity,row.unit_price,row.discount,row.gross_amount,row.net_sales,rid])
            db.commit()
            log['inserted']+=1
            if a.interrupt and log['inserted']==5: raise RuntimeError('simulated interruption')
        loaded=dict(sql('SELECT order_id,net_sales FROM sales').fetchall())
        if any(x.order_id not in loaded or round(float(loaded[x.order_id]),2)!=x.net_sales for x in good.itertuples()): raise ValueError('reconciliation failed')
        if len(good)!=log['inserted']+log['skipped'] or len(raw)!=len(good)+len(bad): raise ValueError('counts differ')
    try:
        log_run()
        if a.mysql:
            import mysql.connector,os
            db=mysql.connector.connect(**cfg['mysql'],password=os.environ['MYSQL_PASSWORD'])
        else:
            db=sqlite3.connect('practice.db')
            db.execute('PRAGMA foreign_keys=ON')
        cur=db.cursor()
        for q in Path('schema.sql').read_text().splitlines()[2:]: sql(q)
        insert('etl_run_log',log.values())
        db.commit()
        ready=True
        masters,raw=extract_data(a.batch,out)
        log.update(source_rows=len(raw))
        good,bad=validate_data(raw,masters,out)
        log.update(valid_rows=len(good),rejected_rows=len(bad))
        if len(bad)>len(raw)*cfg['max_reject_fraction']: raise ValueError('reject threshold exceeded')
        good=transform_data(good,masters,out)
        load_data()
        log['status']='partial_success' if len(bad) else 'success'
        log_run()
        for i,q in enumerate(Path('checks.sql').read_text().splitlines(),1):
            sql(q.replace(':run','?'),(rid,) if ':run' in q else ())
            report=pd.DataFrame(cur.fetchall(),columns=[x[0] for x in cur.description])
            report.to_csv(out/f'check{i}.csv',index=False)
            if i in (6,7,11) and len(report): raise ValueError('SQL check failed '+str(i))
    except Exception as e:
        log.update(status='failed',error=str(e))
        if db:
            try: db.rollback()
            except Exception: pass
    finally:
        try: log_run()
        finally:
            print(log)
            if db: db.close()
    return int(log['status']=='failed')
if __name__=='__main__': raise SystemExit(main())
