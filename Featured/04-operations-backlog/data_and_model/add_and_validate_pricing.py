"""Run generate_and_validate.py first, then this script against the fresh database."""
from contextlib import closing
from pathlib import Path
import csv
import sqlite3
root=Path(__file__).resolve().parent
with closing(sqlite3.connect(root/'operations_backlog.sqlite')) as con:
    con.executescript((root/'pricing.sql').read_text())
    def rows(sql): return con.execute(sql).fetchall()
    def scalar(sql): return rows(sql)[0][0]
    checks=[]
    def eq(label,actual,expected):
        if actual!=expected: raise AssertionError((label,actual,expected))
        checks.append(label)
    eq('Raw database relations valid',rows('PRAGMA foreign_key_check'),[])
    eq('All seven SKUs awarded in each of the three regions',scalar('SELECT COUNT(*) FROM regional_supplier_award'),21)
    eq('Supplier varies for a single part across regions',scalar("SELECT COUNT(DISTINCT supplier_id) FROM regional_supplier_award WHERE sku='FL-102'"),2)
    eq('Three current regional unit costs for the negotiated SKU',scalar("SELECT COUNT(DISTINCT unit_cents) FROM contract_unit_price WHERE sku='FL-102' AND valid_to_exclusive IS NULL"),3)
    eq('No overlapping award price intervals',scalar("""SELECT COUNT(*) FROM contract_unit_price a JOIN contract_unit_price b
      ON a.sku=b.sku AND a.region=b.region AND a.supplier_id=b.supplier_id AND a.valid_from<b.valid_from
      AND (a.valid_to_exclusive IS NULL OR b.valid_from<a.valid_to_exclusive)"""),0)
    eq('One complete forecast row per scenario and work option',rows("""SELECT scenario_id,COUNT(*),COUNT(DISTINCT option_id),SUM(planned_qty) FROM price_scenario_cents GROUP BY scenario_id"""),
       [(i,scalar('SELECT COUNT(*) FROM forecast_buy_lines'),scalar('SELECT COUNT(*) FROM forecast_buy_lines'),scalar('SELECT SUM(planned_qty) FROM forecast_buy_lines')) for i in range(1,6)])
    eq('Forecast only uses not-started lots',scalar('SELECT COUNT(*) FROM forecast_buy_lines f JOIN lot l USING(lot_id) WHERE l.actual_start IS NOT NULL'),0)
    eq('No scenario price applied before its effective date',scalar("SELECT COUNT(*) FROM price_scenario_cents WHERE decision='Applied quote' AND forecast_order_date<effective_on"),0)
    eq('Untargeted parts unchanged',scalar("SELECT COUNT(*) FROM price_scenario_cents WHERE sku<>'FL-102' AND saving_cents<>0"),0)
    eq('Baseline always has zero savings',scalar('SELECT COUNT(*) FROM price_scenario_cents WHERE scenario_id=1 AND saving_cents<>0'),0)
    eq('A region with no quote keeps incumbent and exposes coverage gap',scalar("SELECT COUNT(*)>0 FROM price_scenario_cents WHERE sku='FL-102' AND scenario_id=5 AND region='Midwest' AND decision='No valid regional quote' AND chosen_id=incumbent_id AND saving_cents=0"),1)
    eq('Full switch uses higher quote in Midwest',scalar("SELECT COUNT(*)>0 FROM price_scenario_cents WHERE sku='FL-102' AND scenario_id=3 AND region='Midwest' AND saving_cents<0"),1)
    eq('Selective switch retains cheaper incumbent in Midwest',scalar("SELECT COUNT(*)>0 FROM price_scenario_cents WHERE sku='FL-102' AND scenario_id=4 AND region='Midwest' AND decision='Kept lower incumbent price' AND saving_cents=0"),1)
    eq('Savings match same-volume cost difference',scalar('SELECT COUNT(*) FROM price_scenario_cents WHERE baseline_cents-forecast_cents<>saving_cents'),0)
    eq('Price choice reconciles to independent regional assumptions',rows("""SELECT scenario_id,SUM(saving_cents) FROM price_scenario_cents WHERE sku='FL-102' GROUP BY scenario_id ORDER BY scenario_id"""),[
          (sid,sum(regional.get(region,0)*n for region,n in rows("""SELECT region,SUM(planned_qty) FROM forecast_buy_lines WHERE sku='FL-102' AND forecast_order_date>='2027-01-15' GROUP BY region""")))
          for sid,regional in [(1,{}),(2,{'Mid-Atlantic':-15,'Southeast':20,'Midwest':-8}),
            (3,{'Mid-Atlantic':31,'Southeast':31,'Midwest':-39}),(4,{'Mid-Atlantic':31,'Southeast':31}),(5,{'Mid-Atlantic':42})]])
    eq('Both export keys match the existing model',rows('SELECT lot_id FROM fact_price_scenarios EXCEPT SELECT lot_id FROM dim_lot')+rows('SELECT scope_key FROM fact_price_scenarios EXCEPT SELECT scope_key FROM dim_scope'),[])
    cols=con.execute('SELECT * FROM fact_price_scenarios ORDER BY scenario_id,option_id')
    with (root/'powerbi_csv/fact_price_scenarios.csv').open('w',newline='',encoding='utf-8') as out:
        w=csv.writer(out);w.writerow([c[0] for c in cols.description]);w.writerows(cols)
    (root/'PRICING_VALIDATION.txt').write_text(f'{len(checks)} pricing checks passed\n'+'\n'.join('PASS  '+check for check in checks)+'\n',encoding='utf-8')
    print(f'{len(checks)} pricing checks passed')
    cp=rows("""SELECT scenario, SUM(planned_qty),SUM(baseline_cents),SUM(forecast_cents),SUM(saving_cents)
       FROM price_scenario_cents WHERE sku='FL-102' GROUP BY scenario_id ORDER BY scenario_id""")
    print(cp)
    print(rows("SELECT region,SUM(planned_qty) FROM forecast_buy_lines WHERE sku='FL-102' AND forecast_order_date>='2027-01-15' GROUP BY region"))
    lines=['Synthetic pricing scenario check: FL-102, 90-day forecast. Positive savings = lower modeled cost.']
    lines+= [f'{name}: {qty:,} sq ft | current terms ${base/100:,.2f} | scenario ${cost/100:,.2f} | savings ${savings/100:,.2f}' for name,qty,base,cost,savings in cp]
    (root/'PRICE_REPORT_CHECKS.txt').write_text('\n'.join(lines)+'\n',encoding='utf-8')
