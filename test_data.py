from pathlib import Path
import pandas as pd
from data_tools import validate
ROOT=Path(__file__).resolve().parent
def main():
    original=pd.read_csv(ROOT/'data/ph_dengue_cases2016-2020.csv')
    d=validate(original)
    assert len(d)==1020 and d.Quality_flag.sum()==18
    c=d[d.Region=='Region XIII']
    assert len(c)==60 and c.Dengue_Cases.sum()==35293
    local=pd.read_csv(ROOT/'data/agusan_del_sur_2026.csv')
    assert local.Reported_cases.sum()==2018
    assert local.loc[local.Municipality.eq('Bunawan'),'Reported_cases'].iloc[0]==180
    for bad in [original.drop(columns='Month'),pd.concat([original.iloc[:1],original.iloc[:1]]),original.assign(Dengue_Cases=-1)]:
        try: validate(bad)
        except ValueError: pass
        else: raise AssertionError('Invalid input accepted')
    print('Data validation tests passed.')
if __name__=='__main__':main()
