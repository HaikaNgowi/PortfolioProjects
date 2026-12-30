import unittest
import pandas as pd
from analysis import FEATURES, NUMERIC, CATEGORICAL, prepare, fit_model, evaluate
from detailed_analysis import map_diag_code

class MethodChecks(unittest.TestCase):
    def test_group_isolation_and_predictor_exclusion(self):
        rows=[]
        for i in range(120):
            row={k:i%6 for k in NUMERIC}
            row.update({k:str(i%3) for k in CATEGORICAL})
            row.update(encounter_id=i,patient_nbr=i//2,readmitted="<30" if i%4==0 else "NO",discharge_disposition_id=1)
            rows.append(row)
        X,y,g=prepare(pd.DataFrame(rows))
        self.assertEqual(set(X),set(FEATURES))
        self.assertFalse(set(X)&{"readmitted","encounter_id","patient_nbr","discharge_disposition_id"})
        model,train,test,score=fit_model(X,y,g)
        self.assertFalse(set(g.iloc[train])&set(g.iloc[test]))
        self.assertEqual(sum(evaluate(y.iloc[test],score)["confusion_matrix"].values()),len(test))
    def test_icd9_categories(self):
        self.assertEqual(map_diag_code("250.01"),"Endocrine / metabolic")
        self.assertEqual(map_diag_code("414"),"Circulatory")
        self.assertEqual(map_diag_code("V45"),"Supplemental / external")
        self.assertEqual(map_diag_code("?"),"Unknown")

if __name__ == "__main__": unittest.main()
