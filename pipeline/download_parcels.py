"""Download Class 2 parcel centroids (all dwelling counts) for the given counties from the NJOGIS parcels service.
Usage: python download_parcels.py [county ...] (default: the covered counties)  ->  ../raw/nj_c2_<county>.csv (LAT/LON = parcel centroid)."""
from counties import ACTIVE,parcel_file
import requests,csv,sys,time,concurrent.futures as cf
U="https://services2.arcgis.com/XVOqAjTOJ5P6ngMu/arcgis/rest/services/Parcels_Composite_NJ_WM/FeatureServer/0/query"
F='PAMS_PIN,COUNTY,PCL_MUN,MUN_NAME,PCLBLOCK,PCLLOT,PCLQCODE,PROP_LOC,PROP_CLASS,CALC_ACRE,LAND_DESC,DWELL'.split(',')
def get(p,post=False):
    for t in range(6):
        try:
            r=(requests.post if post else requests.get)(U,data=p if post else None,params=None if post else p,timeout=180);r.raise_for_status();d=r.json()
            if 'error' in d:raise RuntimeError(d['error'])
            return d
        except Exception as e: err=e;time.sleep(4*(t+1))
    raise err
for c in sys.argv[1:] or ACTIVE:
    w=f"COUNTY='{c.upper()}' AND PROP_CLASS='2'"
    ids=sorted(get({'where':w,'returnIdsOnly':'true','f':'json'},post=True)['objectIds'])
    ch=[ids[i:i+1000] for i in range(0,len(ids),1000)]
    def page(x):
        d=get({'objectIds':','.join(map(str,x)),'outFields':','.join(F),'returnGeometry':'false','returnCentroid':'true','outSR':'4326','f':'json'},post=True)
        return [[f['attributes'].get(k) for k in F]+([round(f['centroid']['y'],5),round(f['centroid']['x'],5)] if f.get('centroid') else [None,None]) for f in d['features']]
    with cf.ThreadPoolExecutor(6) as ex: P=list(ex.map(page,ch))
    rows=[r for p in P for r in p]
    with open('../raw/'+parcel_file(c),'w',newline='') as fh:
        wr=csv.writer(fh);wr.writerow(F+['LAT','LON']);wr.writerows(rows)
    print(c,len(ids),len(rows),flush=True)
