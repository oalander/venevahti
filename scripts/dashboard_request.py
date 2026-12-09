"""Apply owner-approved GitHub issue commands; no network or marketplace retrieval."""
import datetime, hashlib, json, math, os
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode
COUNTRIES={'Finland','Sweden','Denmark','Netherlands','Belgium'}
OWNER='oalander'
ROOT=Path(__file__).resolve().parents[1]
def url(v, direct=False):
    if not isinstance(v,str) or len(v)>1200: raise ValueError('Invalid URL')
    u=urlsplit(v)
    if u.scheme!='https' or not u.hostname or u.username or u.password or any(ord(c)<33 for c in v): raise ValueError('Use a valid HTTPS URL')
    if direct and not u.path.strip('/'): raise ValueError('A direct listing link is required')
    return v
def canon(v):
    u=urlsplit(v)
    q=sorted((k,val) for k,val in parse_qsl(u.query,keep_blank_values=True) if not k.lower().startswith('utm_') and k.lower() not in {'fbclid','gclid'})
    return urlunsplit((u.scheme.lower(),u.netloc.lower(),u.path.rstrip('/'),urlencode(q),''))
def label(v,limit):
    if not isinstance(v,str) or not v.strip() or len(v)>limit or any(ord(c)<32 for c in v): raise ValueError('Invalid name')
    return v.strip()
def number(v,lo,hi,integer=False):
    if v is None:return None
    if isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or not lo<=v<=hi or (integer and v!=int(v)):raise ValueError('Invalid number')
    return int(v) if integer else v
def apply(data,sources,cmd,today):
    if not isinstance(cmd,dict):raise ValueError('Expected object')
    act=cmd.get('action')
    if act=='remove-boat':
        key=label(cmd.get('id'),160); before=len(data['ads'])
        data['ads']=[b for b in data['ads'] if b['id']!=key]
        return len(data['ads'])!=before
    if act=='add-boat':
        if cmd.get('permission') is not True:raise ValueError('Publication permission is required')
        u=url(cmd.get('url'),True); model=label(cmd.get('model'),120);country=cmd.get('country')
        if country not in COUNTRIES:raise ValueError('Invalid country')
        if any(canon(b['url'])==canon(u) for b in data['ads'] if b.get('url')):return False
        p=number(cmd.get('price'),1,100000000);y=number(cmd.get('year'),1800,2100,True);ft=number(cmd.get('lengthFt'),1,300)
        b={'id':'saved-'+hashlib.sha256(canon(u).encode()).hexdigest()[:20],'model':model,'country':country,'url':u,'price':p,'year':y,'loa':round(ft*.3048,4) if ft is not None else None,'availability':'unverified','status':'Added by owner; availability not checked','firstSeen':today,'lastSeen':None,'vatStatus':'Unknown','priceHistory':[{'date':today,'price':p,'kind':'Owner entered'}] if p is not None else []}
        data['ads'].append(b);return True
    if act in {'add-source','remove-source','edit-source-search'}:
        u=url(cmd.get('url'));country=cmd.get('country')
        if country not in COUNTRIES|{'All five'}:raise ValueError('Invalid country')
        same=lambda s:canon(s['url'])==canon(u) and s['country']==country
        if act=='remove-source':
            before=len(sources);sources[:]=[s for s in sources if not same(s)];return len(sources)!=before
        if act=='edit-source-search':
            source=next((s for s in sources if same(s)),None)
            if source is None:raise ValueError('Unknown source')
            search=cmd.get('searchUrl') or ''
            if search:
                url(search)
                q=urlsplit(search)
                if any(k.lower() in {'token','session','sessionid','access_token','auth','password','key','api_key'} for k,_ in parse_qsl(q.query,keep_blank_values=True)):raise ValueError('Use a public search URL without credentials')
            mode='saved' if search else 'manual'
            changed=source.get('searchUrl','')!=search or source.get('searchMode')!=mode
            source['searchUrl']=search
            source['searchMode']=mode
            return changed
        if any(same(s) for s in sources):return False
        name=label(cmd.get('name'),100);search=cmd.get('searchUrl') or ''
        if search:url(search)
        sources.append({'name':name,'country':country,'url':u,'searchUrl':search,'mode':'manual','feedUrl':'','authorized':False});return True
    raise ValueError('Unknown action')
def main():
    event=json.loads(Path(os.environ['GITHUB_EVENT_PATH']).read_text())
    issue=event.get('issue',{})
    if os.environ.get('GITHUB_ACTOR')!=OWNER or issue.get('user',{}).get('login')!=OWNER or event.get('action')!='opened':raise ValueError('Only repository owner can submit changes')
    body=issue.get('body') or ''
    if len(body)>6000:raise ValueError('Request too large')
    cmd=json.loads(body)
    if issue.get('title')!='Venevahti: '+str(cmd.get('action')):raise ValueError('Title and action do not match')
    p=ROOT/'data.js';sp=ROOT/'sources.json'
    data=json.loads(p.read_text().split('=',1)[1].strip().rstrip(';'))
    sources=json.loads(sp.read_text());today=datetime.date.today().isoformat()
    if apply(data,sources,cmd,today):
        data['sources']=sources;data['snapshotPublished']=today
        p.write_text('window.YACHT_DATA = '+json.dumps(data,ensure_ascii=False,indent=2)+';\n')
        sp.write_text(json.dumps(sources,ensure_ascii=False,indent=2)+'\n')
        print('Shared collection updated.')
    else:print('No change needed.')
if __name__=='__main__':main()
