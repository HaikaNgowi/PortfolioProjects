"""Validate the delivered database and rerunnable CSV exports."""
import csv
import hashlib
import json
import sqlite3
import sys
from pathlib import Path

from generate import TABLES,VIEWS

ROOT=Path(__file__).resolve().parent
QUOTE='SELECT * FROM {}'

def scalar(db,sql,params=()):
    return db.execute(sql,params).fetchone()[0]

def check(label,test):
    if not test:
        raise AssertionError(label)
    print('PASS',label)

def fingerprint(db):
    digest=hashlib.sha256()
    for table in TABLES:
        digest.update(table.encode())
        rows=db.execute(QUOTE.format(table)+' ORDER BY rowid')
        for row in rows:
            digest.update((json.dumps(row,separators=(',',':'))+'\n').encode())
    return digest.hexdigest()

def main(database):
    db=sqlite3.connect(f'file:{database.resolve().as_posix()}?mode=ro',uri=True)
    check('SQLite integrity',scalar(db,'PRAGMA integrity_check')=='ok')
    check('foreign keys',db.execute('PRAGMA foreign_key_check').fetchall()==[])
    periods=db.execute('SELECT period_id FROM reporting_period ORDER BY period_id').fetchall()
    check('all 60 months from Jan 2021 through Dec 2025',periods==[(f'{y}-{m:02}',) for y in range(2021,2026) for m in range(1,13)])
    check('every reporting month has orders and receipts',scalar(db,"""
        SELECT COUNT(*) FROM reporting_period p
        WHERE EXISTS(SELECT 1 FROM po_line WHERE ordered_on>=p.month_start AND ordered_on<p.next_start)
        AND EXISTS(SELECT 1 FROM receipt WHERE received_on>=p.month_start AND received_on<p.next_start)""")==60)
    check('no receipt before order',scalar(db,'SELECT COUNT(*) FROM receipt JOIN po_line USING(line_id) WHERE received_on<ordered_on')==0)
    check('receipt quantities never exceed ordered units',scalar(db,"""
        SELECT COUNT(*) FROM (SELECT r.line_id,SUM(r.qty) FROM receipt r JOIN po_line p USING(line_id)
        GROUP BY r.line_id,p.qty HAVING SUM(r.qty)>p.qty)""")==0)
    check('receipt fact preserves receipt count and spend', db.execute(
        'SELECT COUNT(*),SUM(spend_cents) FROM receipt_fact').fetchone()==db.execute(
        'SELECT COUNT(*),SUM(r.qty*p.unit_cents) FROM receipt r JOIN po_line p USING(line_id)').fetchone())
    check('delivery month grain is one row per due order line',db.execute("""
        SELECT COUNT(*),COUNT(DISTINCT line_id) FROM delivery_line_month""").fetchone()==(lambda n:(n,n))(
        scalar(db,"SELECT COUNT(*) FROM po_line WHERE original_due>='2021-01-01' AND original_due<'2026-01-01'")))
    check('open due lines fail original OTIF',scalar(db,"SELECT COUNT(*) FROM delivery_line_month WHERE qty_received=0 AND original_otif<>0")==0
          and scalar(db,"SELECT COUNT(*) FROM delivery_line_month WHERE qty_received=0")>0)
    check('split or revised promises change outcomes without adding lines',scalar(db,
          'SELECT COUNT(*) FROM delivery_line_month WHERE original_otif=0 AND revised_otif=1')>0)
    check('post-cutoff revisions never used',scalar(db,"""
        SELECT COUNT(*) FROM delivery_line_month d JOIN reporting_period t USING(period_id)
        WHERE revised_due<>COALESCE((SELECT revised_due FROM promise_revision v WHERE v.line_id=d.line_id
          AND v.recorded_on<t.next_start ORDER BY recorded_on DESC,revision_id DESC LIMIT 1),original_due)
        """)==0)
    check('missing and overlapping contracts flagged without variance',scalar(db,"SELECT COUNT(DISTINCT status) FROM contract_fact")==3
          and scalar(db,"SELECT COUNT(*) FROM contract_fact WHERE status<>'matched' AND ordered_variance_cents IS NOT NULL")==0)
    check('all monthly and year-over-year bridge groups reconcile',db.execute("""SELECT
        COUNT(*),MAX(ABS(current_cents-base_cents-price_cents-volume_cents-mix_cents-new_item_cents-exited_item_cents))
        FROM spend_bridge""").fetchone()[0]==321 and scalar(db,"""
        SELECT MAX(ABS(current_cents-base_cents-price_cents-volume_cents-mix_cents-new_item_cents-exited_item_cents))
        FROM spend_bridge""")<0.00001)
    check('ranking grid has all months and suppliers',scalar(db,'SELECT COUNT(*) FROM supplier_rankings')==720)
    check('low-sample supplier is not delivery or price ranked',db.execute("""
        SELECT delivery_risk_rank,price_risk_rank,delivery_rank_status FROM supplier_rankings
        WHERE period_id='2025-12' AND supplier_id='S12'""").fetchone()==(None,None,'low delivery sample'))
    alder=db.execute("""SELECT period_id,otif_3m_rate FROM supplier_rankings WHERE supplier_id='S01'
        AND period_id IN('2023-12','2024-03') ORDER BY period_id""").fetchall()
    check('Alder delivery decline detectable',alder[0][1]-alder[1][1]>.30)
    check('Cedar is first for above-contract exposure rate in final month',scalar(db,
        "SELECT price_risk_rank FROM supplier_rankings WHERE period_id='2025-12' AND supplier_id='S03'")==1)
    check('Alder is first for spend exposure in final month',scalar(db,
        "SELECT spend_exposure_rank FROM supplier_rankings WHERE period_id='2025-12' AND supplier_id='S01'")==1)
    check('monthly scorecard spend ties to June 2025 source receipts',scalar(db,"""
        SELECT SUM(received_spend_cents) FROM supplier_monthly_scorecard WHERE period_id='2025-06'""")==scalar(db,"""
        SELECT SUM(spend_cents) FROM receipt_fact WHERE received_on>='2025-06-01' AND received_on<'2025-07-01'"""))
    folder=database.parent/'csv'
    if folder.exists():
        for name in TABLES+VIEWS:
            expected=scalar(db,'SELECT COUNT(*) FROM '+name)
            with (folder/(name+'.csv')).open(newline='',encoding='utf-8') as f:
                reader=csv.reader(f)
                header=next(reader)
                actual=sum(1 for _ in reader)
            check(name+' CSV rows and columns match DB',actual==expected and header==[
                c[0] for c in db.execute('SELECT * FROM '+name+' LIMIT 0').description])
    print('SQLite',sqlite3.sqlite_version)
    print('Source order lines incl. edge dates:',scalar(db,'SELECT COUNT(*) FROM po_line'))
    print('Order lines placed in 2021–2025:',scalar(db,"SELECT COUNT(*) FROM po_line WHERE ordered_on>='2021-01-01' AND ordered_on<'2026-01-01'"))
    print('Receipt events received in 2021–2025:',scalar(db,"SELECT COUNT(*) FROM receipt WHERE received_on>='2021-01-01' AND received_on<'2026-01-01'"))
    print('Alder 3-month OTIF (Dec 2023, Mar 2024):',[(a,round(b*100,1)) for a,b in alder])
    print('December 2025 ranked outputs (supplier, delivery, price, spend, OTIF, premium ratio):')
    for row in db.execute("""SELECT supplier_name,delivery_risk_rank,price_risk_rank,spend_exposure_rank,
      ROUND(100*otif_3m_rate,1),ROUND(100*above_contract_3m_ratio,1)
      FROM supplier_rankings WHERE period_id='2025-12' ORDER BY supplier_id"""):
        print(row)
    print('Source fingerprint:',fingerprint(db))

if __name__=='__main__':
    main(Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'procurement.sqlite')
