"""Indicadores locais por dia e cadastro, incluindo registros fora da lista recente."""
from contextlib import closing
from datetime import datetime, timedelta
import json
from pathlib import Path
import sqlite3


def report(database, now, days):
    if type(days) is not int or days not in (7,14,30):
        raise ValueError('Escolha 7, 14 ou 30 dias.')
    first=datetime.fromtimestamp(now).replace(hour=0,minute=0,second=0,microsecond=0)-timedelta(days=days-1)
    begin=first.timestamp()
    dates=[(first+timedelta(days=i)).strftime('%d/%m') for i in range(days)]
    groups={}
    uri=Path(database).resolve().as_uri()+'?mode=ro'
    with closing(sqlite3.connect(uri,uri=True,timeout=2)) as db:
        # Uma leitura curta por lote deixa o gravador avançar entre as consultas.
        stop=db.execute('SELECT coalesce(max(seq),0) FROM history').fetchone()[0]
        cursor=0
        while cursor<stop:
            rows=db.execute('SELECT seq,data FROM history WHERE seq>? AND seq<=? ORDER BY seq LIMIT 750',
                            (cursor,stop)).fetchall()
            if not rows:
                break
            cursor=rows[-1][0]
            for seq,payload in rows:
                item=json.loads(payload)
                end=item['end']
                if not begin<=end<=now:
                    continue
                day=(datetime.fromtimestamp(end).date()-first.date()).days
                key=(day,item['id'])
                if key not in groups:
                    groups[key]=dict(day=day,id=item['id'],ok=0,busy=0,review=0,blocked=0,
                                     duration=0,retries=0,last=None,issue=None)
                row=groups[key]
                status=item['status']
                row[status]+=1
                if status!='blocked':
                    row['duration']+=max(0,end-item['start'])
                    row['retries']+=int(item['attempt']>1)
                event=dict(seq=seq,name=item['name'],path=item['path'],status=status,
                           stage=item['stage'],message=item['message'],end=end)
                if not row['last'] or end>=row['last']['end']:
                    row['last']=event
                if status!='ok' and (not row['issue'] or end>=row['issue']['end']):
                    row['issue']=event
    return dict(dates=dates,rows=list(groups.values()),revision=stop)
