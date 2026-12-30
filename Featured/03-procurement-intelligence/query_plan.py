"""Compare one supplier drill-through query before and after a composite index."""
import sqlite3
from pathlib import Path
from statistics import median
from time import perf_counter

DB=Path(__file__).resolve().parent/'procurement.sqlite'
QUERY="""SELECT line_id,item_id,qty,unit_cents
FROM po_line WHERE supplier_id=? AND ordered_on>=? AND ordered_on<? ORDER BY ordered_on,line_id"""
PARAMS=('S01','2025-06-01','2025-07-01')

def run(db):
    plan=[r[3] for r in db.execute('EXPLAIN QUERY PLAN '+QUERY,PARAMS)]
    expected=db.execute(QUERY,PARAMS).fetchall()
    timings=[]
    for _ in range(80):
        start=perf_counter()
        assert db.execute(QUERY,PARAMS).fetchall()==expected
        timings.append((perf_counter()-start)*1000)
    return plan,expected,round(median(timings),3)

if __name__=='__main__':
    m=sqlite3.connect(':memory:')
    with sqlite3.connect(DB) as source:
        source.backup(m)
    # Remove alternative date index too for the unindexed baseline.
    m.execute('DROP INDEX idx_po_supplier_order')
    m.execute('DROP INDEX idx_po_ordered')
    before,left,t1=run(m)
    m.execute('CREATE INDEX idx_po_supplier_order ON po_line(supplier_id,ordered_on)')
    after,right,t2=run(m)
    assert left==right and left
    assert any('SCAN' in p for p in before)
    assert any('idx_po_supplier_order' in p for p in after)
    print('Baseline:', '; '.join(before))
    print('Indexed:', '; '.join(after))
    print('Identical rows:', len(left))
    print(f'In-memory SQLite median across 80 runs: {t1} ms without index, {t2} ms with index.')
    print('One machine and query; this does not predict SQL Server or BI refresh performance.')
