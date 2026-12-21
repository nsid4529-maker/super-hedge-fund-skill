"""Keep only the columns the bond pod uses from the Open Source Bond Asset Pricing monthly panel (CC BY 4.0)."""
import sys,tempfile,zipfile
from pathlib import Path
from book import pd
from bond import COLUMNS
import pyarrow.parquet as pq
DATA=Path(__file__).resolve().parent/'data'
def main():
    with zipfile.ZipFile(DATA/'osbap_main_data_2026.zip') as z,tempfile.TemporaryDirectory(dir=DATA) as tmp:
        name=next(n for n in z.namelist() if Path(n).name.startswith('main_panel') and n.endswith('.parquet'))
        path=z.extract(name,tmp);missing=set(COLUMNS)-set(pq.read_schema(path).names)
        if missing:raise ValueError(f'Missing columns: {missing}')
        d=pd.read_parquet(path,columns=COLUMNS).astype({'cusip':object,'issuer_cusip':object})
    d.to_parquet(DATA/'bonds.parquet');return d
if __name__=='__main__':
    d=main();print(d.shape,d.date.min(),d.date.max());print(d.describe(percentiles=[.01,.5,.99]).T.to_string());print(d.ret_type.value_counts(),d.country.value_counts().head(3),d['144a'].value_counts(),d.spc_rat.value_counts(dropna=False))
