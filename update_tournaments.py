import json, re, time, urllib.request, datetime
from pathlib import Path
API = 'https://play.limitlesstcg.com/api'
def get(path):
    req=urllib.request.Request(API+path,headers={'User-Agent':'NAGI-Team-Builder/1.2 (public VGC statistics)'})
    with urllib.request.urlopen(req,timeout=30) as f: return json.load(f)
def norm(x): return re.sub(r'[^a-z0-9]','',str(x or '').lower())
roster={p['id']:p for p in json.loads(Path('roster.json').read_text())['pokemon']}
stones=json.loads(Path('mega-stones.json').read_text())
def species(p):
    if not isinstance(p,dict): return None
    name=p.get('pokemon') or p.get('species') or p.get('name') or p.get('id')
    if isinstance(name,dict): name=name.get('name') or name.get('id')
    item=p.get('item') or p.get('heldItem') or p.get('held_item')
    if isinstance(item,dict): item=item.get('name') or item.get('id')
    key=norm(name)
    if key not in roster: return None
    choices=[x for x in stones.get(norm(item),[]) if x in roster and roster[x]['num']==roster[key]['num']]
    if len(choices)==1: return choices[0]
    if len(choices)>1:
        exact=[x for x in choices if x.startswith(key)]
        if len(exact)==1:return exact[0]
    return key
def teamlist(row):
    d=row.get('decklist')
    if isinstance(d,dict): d=d.get('pokemon') or d.get('team') or d.get('pokemons') or d.get('members')
    if not isinstance(d,list):return None
    ids=[species(p) for p in d]
    if len(ids)!=6 or not all(ids) or len({roster[x]['num'] for x in ids})!=6:return None
    return ids
def md(e):
    return (e.get('date','') >= '2026-12-02T02:00' and e.get('date','') < '2027-03-03T02:00' and (norm(e.get('format')) in ('md','regmd','regulationmd','regulationsetmd','2026md') or re.search(r'(?<![a-z0-9])m[ -]?d(?![a-z0-9])',e.get('name',''),re.I)))
def run():
    target=Path('tournaments.json')
    old=json.loads(target.read_text())
    events={e['id']:e for e in old.get('events',[])}
    teams=[t for t in old.get('teams',[]) if t['event'] in events]
    listing=get('/tournaments?game=VGC&limit=100')
    candidates=[e for e in listing if md(e) and e.get('players',0)>=16 and e['id'] not in events]
    print('M-D candidates:',len(candidates),'recent VGC entries:',len(listing))
    for e in candidates[:20]:
        try:
            time.sleep(0.7)
            rows=get('/tournaments/'+e['id']+'/standings')
            valid=[]
            for row in rows:
                place=row.get('placing')
                if not isinstance(place,int) or place<1 or place>8:continue
                ids=teamlist(row)
                if ids:valid.append({'event':e['id'],'place':place,'ids':ids})
            if valid:
                events[e['id']]={k:e[k] for k in ('id','name','date','players')}
                teams.extend(valid)
            else:
                sample=next((r.get('decklist') for r in rows if r.get('decklist')),None)
                print('No valid teams',e['id'],'decklist shape',str(sample)[:420])
        except Exception as ex:print('Event skipped:',e['id'],ex)
    if teams:
        snapshot={'source':'Limitless Play API','format':'M-D','updated_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'events':list(events.values()),'teams':teams}
        target.write_text(json.dumps(snapshot,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
    print('Total events',len(events),'top-eight team sheets',len(teams))
try:run()
except Exception as e:print('::warning::Tournament data retained:',e)
