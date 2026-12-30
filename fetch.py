"""공공데이터포털에서 어도 현황과 개보수 기록을 work/에 받는다. 다운로드 단추와 같은 순서를 따른다."""
import concurrent.futures as cf
import json
import re
import urllib.parse
import urllib.request
from pathlib import Path

WORK = Path(__file__).parent / 'work'
S='https://www.data.go.kr'
def get(u): return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0','Referer':S+'/'}),timeout=90)
def one(i):
    t=get(f'{S}/data/{i}/fileData.do').read().decode('utf-8','ignore')
    pk=re.search(r'publicDataDetailPk" value="([^"]+)',t)[1]
    j=json.loads(get(f'{S}/tcs/dss/selectFileDataDownload.do?'+urllib.parse.urlencode({'publicDataPk':i,'publicDataDetailPk':pk})).read())
    r=get(f"{S}/cmm/cmm/fileDownload.do?"+urllib.parse.urlencode({'atchFileId':j['atchFileId'],'fileDetailSn':j['fileDetailSn'],'dataNm':j['dataSetFileDetailInfo']['dataNm']}))
    b=r.read(); (WORK / f'{i}.raw').write_bytes(b)
    return i,j['dataSetFileDetailInfo']['dataNm'],len(b),b[:4],r.headers.get('Content-Type')
if __name__=='__main__':
    WORK.mkdir(exist_ok=True)
    with cf.ThreadPoolExecutor(3) as ex:
        for f in [ex.submit(one,i) for i in ('15106094', '15148483')]:
            try: print(f.result())
            except Exception as e: print('ERR',repr(e)[:300])
