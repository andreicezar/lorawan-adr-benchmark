import pandas as pd
df = pd.read_csv('/home/andrei/dev/ns3/ns-3-dev/results/run_adropt_20260509_154423/adropt_summary.csv')
print('der_extr range:', df['der_extr'].min(), df['der_extr'].max())
print('der_err range:', df['der_err'].min(), df['der_err'].max())
print('rows with der_extr>1:', len(df[df['der_extr']>1.0]))
print('rows with der_err>1:', len(df[df['der_err']>1.0]))
print('rows with der_err<0:', len(df[df['der_err']<0]))
fec_on = df[df['fec']=='true']
print('fec=true rows:', len(fec_on))
if not fec_on.empty:
    print('fec_recovered range:', fec_on['fec_recovered'].min(), fec_on['fec_recovered'].max())
    print('source_sent range:', fec_on['source_sent'].min(), fec_on['source_sent'].max())
    over = fec_on[fec_on['fec_recovered'] > fec_on['source_sent']]
    print('fec_recovered > source_sent:', len(over))
    if not over.empty:
        print(over[['nDevices','nGateways','fec','mac_sent','mac_received','der_extr','der_err','fec_recovered','source_sent']].to_string())

# Now simulate what the heatmap code does
from pathlib import Path
import sys
sys.path.insert(0, '/home/andrei/dev/ns3/ns-3-dev')
from lora_analysis.loaders import AdroptLoader
loader = AdroptLoader(Path('/home/andrei/dev/ns3/ns-3-dev/results/run_adropt_20260509_154423'))
loaded = loader.load()
print('\n=== After AdroptLoader ===')
print('der_extr range:', loaded['der_extr'].min(), loaded['der_extr'].max())
print('der_err range:', loaded['der_err'].min(), loaded['der_err'].max())
fec_loaded = loaded[loaded['fec']==True]
print('fec=True rows after loading:', len(fec_loaded))
if not fec_loaded.empty:
    print('der_err range (fec=True):', fec_loaded['der_err'].min(), fec_loaded['der_err'].max())
    print('der_extr range (fec=True):', fec_loaded['der_extr'].min(), fec_loaded['der_extr'].max())
    bad = fec_loaded[fec_loaded['der_err'] > 1.0]
    print('der_err > 1.0 (fec=True):', len(bad))
    if not bad.empty:
        print(bad[['nDevices','nGateways','fec','mac_sent','mac_received','der_extr','der_err','fec_recovered','source_sent']].to_string())
