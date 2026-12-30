"""Generate a five-year fictional procurement database and import-ready CSVs."""
import argparse
import csv
import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SEED = 772025
SUPPLIERS = [
    ('S01','Alder Reach Supply'), ('S02','Blue Mill Distribution'),
    ('S03','Cedar Span Components'), ('S04','Driftwood Trade Co.'),
    ('S05','Elm Basin Industrial'), ('S06','Fieldstone Sourceworks'),
    ('S07','Granite Vale Supply'), ('S08','Harbor Finch Materials'),
    ('S09','Iron Fern Distribution'), ('S10','Juniper Trace Supply'),
    ('S11','Kestrel Ridge Components'), ('S12','Larkspur Specialty'),
]
CATEGORIES = [('Fasteners','box'),('Panels','each'),('Trim','each')]
ITEMS = [(f'I{i:02}',f'{category} grade {j+1}',category,uom)
         for i,(category,uom,j) in enumerate(
             [(c,u,j) for c,u in CATEGORIES for j in range(6)],1)]
VOLUMES = [59,46,40,38,37,33,31,29,27,26,22,2]
TABLES = ('supplier','item','po_line','receipt','promise_revision','contract_price',
          'reporting_period','comparison','calendar_day')
VIEWS = ('receipt_fact','delivery_line_month','contract_fact','spend_bridge',
         'supplier_monthly_scorecard','supplier_rankings')

def month_starts(first, last):
    yr, mo = first.year, first.month
    while date(yr,mo,1) < last:
        nxt = date(yr+1,1,1) if mo==12 else date(yr,mo+1,1)
        yield date(yr,mo,1), nxt
        yr,mo = nxt.year,nxt.month

def populate(db):
    rng = random.Random(SEED)
    periods = [(d.strftime('%Y-%m'),d.isoformat(),n.isoformat())
               for d,n in month_starts(date(2021,1,1),date(2026,1,1))]
    comparisons = [(periods[i-gap][0],periods[i][0])
                   for gap in (1,12) for i in range(gap,len(periods))]
    db.executemany('INSERT INTO supplier VALUES (?,?)',SUPPLIERS)
    db.executemany('INSERT INTO item VALUES (?,?,?,?)',ITEMS)
    db.executemany('INSERT INTO reporting_period VALUES (?,?,?)',periods)
    db.executemany('INSERT INTO comparison VALUES (?,?)',comparisons)
    day = date(2020,12,1)
    days = []
    while day<=date(2026,2,28):
        days.append((day.isoformat(),day.year,day.month,day.strftime('%Y-%m'),(day.month-1)//3+1))
        day+=timedelta(days=1)
    db.executemany('INSERT INTO calendar_day VALUES (?,?,?,?,?)',days)

    prices = {}
    contracts = []
    for i,(sup,_) in enumerate(SUPPLIERS,1):
        for j,(item,*_) in enumerate(ITEMS,1):
            for yr in range(2020,2026):
                for mo in (1,7):
                    idx = (yr-2020)*2+int(mo==7)
                    rate = (375+213*j+17*i)*(100+idx*2)//100
                    prices[sup,item,yr,mo] = rate
                    # Intentional missing contract for a single item and year.
                    if (sup,item,yr)==('S10','I18',2025):
                        continue
                    end = date(yr,7,1) if mo==1 else date(yr+1,1,1)
                    contracts.append((f'C{len(contracts)+1:05}',sup,item,
                                      date(yr,mo,1).isoformat(),end.isoformat(),rate))
    # Intentional overlap, introduced explicitly rather than hidden by a tie-break.
    contracts.append(('C_OVERLAP','S09','I03','2025-01-01','2025-07-01',999))
    db.executemany('INSERT INTO contract_price VALUES (?,?,?,?,?,?)',contracts)

    orders,receipts,revisions = [],[],[]
    seasonal = (.88,.87,1.02,1.07,1.10,1.15,1.19,1.15,1.07,.99,.91,.82)
    for start,end in month_starts(date(2020,12,1),date(2026,1,1)):
        for sidx,(sup,_) in enumerate(SUPPLIERS):
            target = VOLUMES[sidx]
            n = 2 if sup=='S12' else max(1,round(target*seasonal[start.month-1]*
                     (1+max(start.year-2021,0)*.045)*rng.uniform(.90,1.10)))
            if start.year==2020:
                n=max(1,n//2)
            for _ in range(n):
                offset=rng.randint(15 if start.year==2020 else 0,(end-start).days-1)
                ordered=start+timedelta(days=offset)
                # Seasonal item mix plus a deliberately rare line.
                item=ITEMS[rng.choices(range(len(ITEMS)),weights=[
                    (4 if j//6==start.month%3 else 2)+(1 if j%3==sidx%3 else 0)
                    for j in range(len(ITEMS))],k=1)[0]][0]
                q=rng.randint(8,100)*(3 if sup=='S01' else 1)
                base=prices[sup,item,start.year,1 if start.month<7 else 7]
                above = rng.randint(9,16) if sup=='S03' and start.year>=2024 else rng.choice([0,0,0,-2,1,2])
                price=(base*(100+above)+50)//100
                due=ordered+timedelta(days=rng.randint(7,27))
                lid=f'L{len(orders)+1:06}'
                orders.append((lid,sup,item,ordered.isoformat(),due.isoformat(),q,price))

                risk = .60 if sup=='S01' and due>=date(2024,1,1) else (
                       .14 if sup=='S01' else (.53 if sup=='S12' else .09+sidx*.012))
                is_late=rng.random()<risk
                # Most late lines ultimately arrive; a small subset never arrives.
                if is_late and rng.random()<.065:
                    continue
                final=due+timedelta(days=rng.randint(2,15) if is_late else -rng.randint(0,5))
                if is_late and rng.random()<.44:
                    cutoff=due-timedelta(days=2)
                    moved=due+timedelta(days=rng.randint(4,14))
                    revisions.append((f'V{len(revisions)+1:06}',lid,cutoff.isoformat(),moved.isoformat()))
                    if rng.random()<.12:
                        revisions.append((f'V{len(revisions)+1:06}',lid,
                                          (due+timedelta(days=2)).isoformat(),
                                          (moved+timedelta(days=4)).isoformat()))
                if rng.random()<.29:
                    partial=rng.randint(1,q-1)
                    early=max(ordered,final-timedelta(days=rng.randint(0,7)))
                    receipts.append((f'R{len(receipts)+1:06}',lid,early.isoformat(),partial))
                    q-=partial
                receipts.append((f'R{len(receipts)+1:06}',lid,final.isoformat(),q))
    db.executemany('INSERT INTO po_line VALUES (?,?,?,?,?,?,?)',orders)
    db.executemany('INSERT INTO receipt VALUES (?,?,?,?)',receipts)
    db.executemany('INSERT INTO promise_revision VALUES (?,?,?,?)',revisions)
    db.commit()

def export(db, out):
    out.mkdir(exist_ok=True)
    for name in TABLES+VIEWS:
        sql = 'SELECT * FROM '+name
        cur=db.execute(sql)
        with (out/(name+'.csv')).open('w',newline='',encoding='utf-8') as f:
            writer=csv.writer(f)
            writer.writerow([c[0] for c in cur.description])
            writer.writerows(cur)

def build(database, csv_dir):
    # Build only fresh copies; never clobber an existing DB.
    if database.exists():
        raise FileExistsError(f'{database} exists; use a new output directory')
    database.parent.mkdir(parents=True,exist_ok=True)
    with sqlite3.connect(database) as db:
        db.executescript((ROOT/'01_schema.sql').read_text(encoding='utf-8'))
        populate(db)
        db.executescript((ROOT/'02_analytics.sql').read_text(encoding='utf-8'))
        db.executescript((ROOT/'03_indexes.sql').read_text(encoding='utf-8'))
        if csv_dir is not None:
            export(db,csv_dir)

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--output',type=Path,default=ROOT/'rebuilt')
    cli.add_argument('--no-csv',action='store_true')
    args=cli.parse_args()
    build(args.output/'procurement.sqlite',None if args.no_csv else args.output/'csv')
    print(f'Database generated: {args.output/"procurement.sqlite"}')
