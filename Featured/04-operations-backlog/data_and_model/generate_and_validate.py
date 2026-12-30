import csv
import datetime as dt
import pathlib
import random
import sqlite3
from contextlib import closing

ROOT=pathlib.Path(__file__).resolve().parent
ASOF=dt.date(2026,12,16)
R=random.Random(2712026)
def date_add(d, n): return d+dt.timedelta(days=n)
def pick_date(start, end): return date_add(start,R.randrange((end-start).days+1))
def to_end(n): return date_add(ASOF,n)
markets=[
 ('M01','Chesapeake','MD','Mid-Atlantic','Suburban'),
 ('M02','Piedmont','VA','Mid-Atlantic','Exurban'),
 ('M03','Allegheny','PA','Mid-Atlantic','Suburban'),
 ('M04','Sandhills','NC','Southeast','Suburban'),
 ('M05','Upstate Ridge','SC','Southeast','Exurban'),
 ('M06','Gulf Pines','GA','Southeast','Urban infill'),
 ('M07','Great Lakes','OH','Midwest','Suburban'),
 ('M08','Prairie Bend','IN','Midwest','Exurban'),
 ('M09','River Bluffs','KY','Midwest','Urban infill')
]
parts=[
 ('FL-101','Engineered oak','Flooring','Floor Finishes','sq ft'),
 ('FL-102','Luxury vinyl plank','Flooring','Floor Finishes','sq ft'),
 ('FL-103','Carpet','Flooring','Floor Finishes','sq ft'),
 ('CB-201','Painted shaker','Cabinets','Interior Finish','linear ft'),
 ('CB-202','Wood slab','Cabinets','Interior Finish','linear ft'),
 ('CT-301','Quartz surface','Countertops','Interior Finish','sq ft'),
 ('CT-302','Laminate surface','Countertops','Interior Finish','sq ft')
]
part_info={p[0]:p for p in parts}
rates={'FL-101':(625,295),'FL-102':(325,225),'FL-103':(175,105),
       'CB-201':(14200,4400),'CB-202':(12100,4200),'CT-301':(6000,2850),'CT-302':(2700,1750)}
names=['Aspen','Birch','Cedar','Dogwood','Elm','Fir','Grove','Hawthorn','Juniper',
       'Laurel','Maple','Oak','Pine','Redwood','Spruce','Sycamore','Willow','Yew']
places=[(f'C{i+1:02}',name+' Landing',markets[i//2][0]) for i,name in enumerate(names)]
status_plan=[('Settled',y,i) for y,count in [(2023,440),(2024,490),(2025,530),(2026,475)] for i in range(count)]
status_plan.extend([('Started',2026,i) for i in range(150)])
status_plan.extend([('Not started',2026,i) for i in range(110)])

db=ROOT/'operations_backlog.sqlite'
if db.exists():
    db.unlink()
with closing(sqlite3.connect(db)) as con:
    c=con.cursor()
    c.executescript((ROOT/'schema.sql').read_text())
    def add(name,*values):
        c.execute('INSERT INTO '+name+' VALUES ('+','.join('?' for _ in values)+')',
                  tuple(v.isoformat() if isinstance(v,dt.date) else v for v in values))
    for row in markets: add('market',*row)
    for row in places: add('community',*row)
    for row in parts: add('part',*row)
    oe=we=de=ie=pe=0
    for lot_no,(status,y,i) in enumerate(status_plan,1):
        lot_id=f'LOT-{lot_no:05}'
        site=(R.randrange(len(places)) if status!='Started' or i>=25 else i%2)
        community_id,_,market_id=places[site]
        st=(R.choices(['Sold','Spec','Model'],weights=[84,13,3])[0]
            if status!='Settled' else 'Sold')
        if status=='Settled':
            settle=pick_date(dt.date(y,1,1),min(ASOF,dt.date(y,12,31)))
            started=date_add(settle,-R.randint(105,210))
            planned=date_add(started,-R.randint(0,14))
        elif status=='Started':
            settle=None; started=to_end(-R.randint(44,165)); planned=date_add(started,-R.randint(0,14))
        else:
            settle=started=None; planned=to_end(R.randint(1,110))
        contract=(min(ASOF,date_add(planned,-R.randint(15,120))) if st=='Sold' else None)
        add('lot',lot_id,community_id,st,contract,planned,started,settle)
        items=[
          ('Main level',R.choice(['FL-101','FL-102']),R.randint(360,950)),
          ('Upper level',R.choice(['FL-102','FL-103']),R.randint(240,810)),
          ('Kitchen',R.choice(['CB-201','CB-202']),R.randint(16,36)),
          ('Kitchen',R.choice(['CT-301','CT-302']),R.randint(30,66))
        ]
        if R.random()<.28: items.append(('Bath',R.choice(['CT-301','CT-302']),R.randint(12,30)))
        for j,(area,sku,qty) in enumerate(items):
            oe+=1; opt=f'OPT-{oe:06}'
            label='Upgraded finish' if sku in ['FL-101','CB-201','CT-301'] else 'Standard finish'
            add('lot_option',opt,lot_id,sku,area,label)
            name,cat,phase,unit=part_info[sku][1:]
            mat,lab=rates[sku]
            scale=1.0+.032*(y-2023)+.01*(site%5)
            mat=int(mat*scale); lab=int(lab*scale)
            if status=='Not started':
                add('planned_backlog',opt,qty,mat,lab)
                continue
            we+=1; work=f'WK-{we:06}'
            add('started_estimate',work,opt,qty,mat,lab)
            if status=='Settled':
                due=date_add(settle,-R.randint(14,44)); done=date_add(due,R.randint(-3,6))
                received=qty; installed=qty
            else:
                due=to_end(R.randint(-20,32)) if R.random()>.08 else None
                done=min(ASOF,to_end(-R.randint(0,14)))
                chance=R.random()
                if due and due<ASOF:
                    installed=qty if chance<.38 else int(qty*.55) if chance<.60 else 0
                else: installed=0 if chance<.83 else int(qty*.35)
                received=max(installed, int(qty*R.choice([0,.4,1,1])))
                # Stress-test late flooring demand in one fictional market.
                if i<25 and j<2:
                    due=to_end(R.randint(-12,10)); installed=0
                    received=0 if R.random()<.75 else int(qty*.45)
            if due is not None: add('install_schedule',work,due)
            if received:
                stamp=(date_add(done,-R.randint(3,8)) if settle else date_add(max(started,done),-2))
                pieces=[received//2,received-received//2] if received>1 and R.random()<.34 else [received]
                for k,np in enumerate(pieces):
                    de+=1; add('delivery',de,work,date_add(stamp,k),np)
            if installed:
                pieces=[installed//2,installed-installed//2] if installed>1 and R.random()<.26 else [installed]
                for k,np in enumerate(pieces):
                    ie+=1; add('installation',ie,work,date_add(done,k-len(pieces)+1),np)
            if status=='Settled':
                for comp,expected in [('Material',qty*mat),('Labor',qty*lab)]:
                    factor=R.uniform(.92,1.12)
                    if y==2025 and market_id in ('M04','M05','M06') and cat=='Cabinets' and comp=='Material':
                        factor+=.16
                    actual=int(expected*factor)
                    first=int(actual*.61)
                    tx=[first,actual-first] if R.random()<.36 else [actual]
                    for n,val in enumerate(tx):
                        pe+=1; add('ledger',pe,lot_id,phase,cat,comp,date_add(done,2+n),val,'Charge')
                    if R.random()<.045:
                        pe+=1; add('ledger',pe,lot_id,phase,cat,comp,date_add(done,4),-int(actual*.035),'Credit')
        if status=='Settled' and R.random()<.16:
            pe+=1; add('ledger',pe,lot_id,'Interior Finish',None,'Other',date_add(settle,-1),R.randint(8000,90000),'Charge')
    c.executescript((ROOT/'reporting.sql').read_text())
    con.commit()
    def scalar(s):return con.execute(s).fetchone()[0]
    def rows(s):return con.execute(s).fetchall()
    def assert_eq(label,actual,expected):
        if actual!=expected: raise AssertionError(f'{label}: {actual} != {expected}')
        checks.append(label)
    checks=[]
    assert_eq('SQLite integrity', scalar('PRAGMA integrity_check'),'ok')
    assert_eq('Foreign keys',rows('PRAGMA foreign_key_check'),[])
    assert_eq('Lot count',scalar('SELECT COUNT(*) FROM dim_lot'),2195)
    assert_eq('Full settlement years plus current partial year',rows("SELECT substr(settlement_date,1,4),COUNT(*) FROM lot WHERE settlement_date IS NOT NULL GROUP BY 1 ORDER BY 1"),[('2023',440),('2024',490),('2025',530),('2026',475)])
    for label,col,num in [('Regions','region',3),('States','state',9),('Markets','market',9),('Market types','market_type',3),('Communities','community',18)]:
        assert_eq(label,scalar(f'SELECT COUNT(DISTINCT {col}) FROM dim_lot'),num)
    assert_eq('Current plans cover 110 non-started lots',scalar('SELECT COUNT(DISTINCT lot_id) FROM fact_planned_demand'),110)
    assert_eq('No snapshots or started lots in planned demand',scalar('SELECT COUNT(*) FROM fact_planned_demand JOIN lot USING(lot_id) WHERE actual_start IS NOT NULL OR settlement_date IS NOT NULL'),0)
    assert_eq('No overlap between planning and open installation lots',rows('SELECT lot_id FROM fact_planned_demand INTERSECT SELECT lot_id FROM fact_install_readiness'),[])
    assert_eq('Install events do not exceed recorded delivered quantity',scalar('SELECT COUNT(*) FROM open_work_internal WHERE installed_qty>received_qty'),0)
    assert_eq('Open install output matches eligible underlying work IDs',scalar('SELECT COUNT(*) FROM fact_install_readiness'),scalar("""SELECT COUNT(*) FROM started_estimate e JOIN lot_option o USING(option_id) JOIN lot l USING(lot_id) WHERE l.actual_start IS NOT NULL AND l.settlement_date IS NULL AND e.planned_qty>COALESCE((SELECT SUM(installed_qty) FROM installation WHERE work_id=e.work_id AND installed_on<='2026-12-16'),0)"""))
    assert_eq('Partial deliveries match sum of source events',scalar('SELECT COUNT(*) FROM open_work_internal o WHERE o.received_qty <> COALESCE((SELECT SUM(received_qty) FROM delivery d WHERE d.work_id=o.work_id AND d.received_on<=o.report_date),0)'),0)
    assert_eq('Work ID does not multiply at joins',scalar('SELECT COUNT(*)-COUNT(DISTINCT work_id) FROM fact_install_readiness'),0)
    assert_eq('Delivery does not imply installation',scalar("SELECT COUNT(*)>0 FROM fact_install_readiness WHERE material_status='Material ready' AND installed_qty=0"),1)
    assert_eq('Unscheduled work has no calendar week',scalar("SELECT COUNT(*) FROM fact_install_readiness WHERE due_status='Needs scheduling' AND schedule_week IS NOT NULL"),0)
    assert_eq('Schedule-week dates are Monday',scalar("SELECT COUNT(*) FROM fact_install_readiness WHERE schedule_week IS NOT NULL AND strftime('%w',schedule_week)<>'1'"),0)
    assert_eq('Posted amount ties to ledger, including credits',scalar('SELECT SUM(actual_cents) FROM settled_cost_cents'),scalar('SELECT SUM(posted_cents) FROM ledger JOIN lot USING(lot_id) CROSS JOIN settings WHERE posted_on<=report_date AND settlement_date<=report_date'))
    assert_eq('Estimate ties to started estimates for settled lots',scalar('SELECT SUM(estimated_cents) FROM settled_cost_cents'),scalar('SELECT SUM(e.planned_qty*(e.material_unit_cents+e.labor_unit_cents)) FROM started_estimate e JOIN lot_option USING(option_id) JOIN lot USING(lot_id) CROSS JOIN settings WHERE settlement_date<=report_date'))
    assert_eq('Unallocated postings preserved',scalar("SELECT SUM(actual_cents) FROM settled_cost_cents WHERE category='Unallocated'"),scalar('SELECT SUM(posted_cents) FROM ledger WHERE category IS NULL'))
    assert_eq('Variance adds up',scalar('SELECT SUM(variance_cents) FROM settled_cost_cents'),scalar('SELECT SUM(actual_cents)-SUM(estimated_cents) FROM settled_cost_cents'))
    assert_eq('All report scope keys resolve',rows('SELECT scope_key FROM fact_settled_cost EXCEPT SELECT scope_key FROM dim_scope'),[])
    assert_eq('All report lot keys resolve',rows('SELECT lot_id FROM fact_install_readiness EXCEPT SELECT lot_id FROM dim_lot'),[])
    assert_eq('Synthetic market stress case is visible',scalar("""SELECT COUNT(*) FROM fact_install_readiness JOIN dim_lot USING(lot_id) JOIN dim_scope USING(scope_key) WHERE market='Chesapeake' AND category='Flooring' AND material_status<>'Material ready' AND due_status IN ('Overdue','Due today','Next 14 days')""")>=30,True)
    assert_eq('2025 Southeast cabinet material variance is positive',scalar("""SELECT SUM(variance) FROM fact_settled_cost JOIN dim_lot USING(lot_id) JOIN dim_scope USING(scope_key) WHERE settlement_year=2025 AND region='Southeast' AND category='Cabinets' AND component='Material'""")>0,True)
    folder=ROOT/'powerbi_csv'
    folder.mkdir(exist_ok=True)
    counts={}
    for name,sort in [('dim_lot','lot_id'),('dim_scope','scope_key'),('fact_planned_demand','lot_id,option_id'),('fact_install_readiness','priority_order'),('fact_settled_cost','lot_id,scope_key,component')]:
        result=con.execute(f'SELECT * FROM {name} ORDER BY {sort}')
        with (folder/f'{name}.csv').open('w',newline='',encoding='utf-8') as f:
            w=csv.writer(f); w.writerow([d[0] for d in result.description]); w.writerows(result)
        counts[name]=scalar(f'SELECT COUNT(*) FROM {name}')
    (ROOT/'VALIDATION.txt').write_text(f'{len(checks)} checks passed\n'+'\n'.join('PASS  '+x for x in checks)+'\n\nCSV rows (excluding headers):\n'+'\n'.join(f'{k}: {v:,}' for k,v in counts.items())+'\n',encoding='utf-8')
    print(f'{len(checks)} checks passed:',counts)
    print(rows("""SELECT settlement_year,COUNT(DISTINCT lot_id),ROUND(SUM(estimated_spend),2),ROUND(SUM(posted_spend),2) FROM fact_settled_cost GROUP BY settlement_year"""))
