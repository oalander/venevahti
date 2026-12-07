#!/usr/bin/env python3
"""Refresh authorized normalized JSON feeds, retain observations, send optional email.
No automatic requests to ordinary marketplace websites; no credentials in public files.
"""
import argparse, datetime as dt, hashlib, json, os, re, smtplib, ssl, sys
from email.message import EmailMessage
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode
from urllib.request import Request, urlopen

ROOT=Path(__file__).resolve().parents[1]
COUNTRIES={'Finland','Sweden','Denmark','Netherlands','Belgium'}
NUMS={'year','price','loa','beam','draft','displacement','hours','engineYear','mainYear','headYear','sek'}
TEXTS={'model','country','location','status','cabins','hp','engine','rigging','notes','vatStatus','url','source','photo','physicalBoatId'}
VAT={'Paid (reported)','Not paid (reported)','Unknown'}

def read_data(root): return json.loads((root/'data.js').read_text(encoding='utf-8').split('=',1)[1].strip().rstrip(';'))
def write_data(root,d):
    p=root/'data.js'; tmp=p.with_suffix('.tmp'); tmp.write_text('window.YACHT_DATA = '+json.dumps(d,ensure_ascii=False,indent=2)+';\n',encoding='utf-8'); tmp.replace(p)
def https(value):
    if not isinstance(value,str): return None
    u=urlsplit(value); return value if u.scheme=='https' and u.hostname and not u.username and not u.password else None
def canon(value):
    if not https(value): return None
    u=urlsplit(value); q=urlencode(sorted((k,v) for k,v in parse_qsl(u.query,keep_blank_values=True) if not k.lower().startswith('utm_') and k.lower() not in {'fbclid','gclid'})); return urlunsplit(('https',u.netloc.lower(),u.path.rstrip('/'),q,''))
def fetch(url):
    if not https(url): raise ValueError('Feed must use HTTPS')
    with urlopen(Request(url,headers={'User-Agent':'YachtFinder/3.0 (authorized feed reader)','Accept':'application/json'}),timeout=30) as f:
        if not https(f.geturl()): raise ValueError('Non-HTTPS redirect')
        raw=f.read(8_000_001)
    if len(raw)>8_000_000: raise ValueError('Feed exceeds 8 MB limit')
    data=json.loads(raw); rows=data.get('boats') if isinstance(data,dict) else data
    if not isinstance(rows,list): raise ValueError('Expected array or {"boats": [...]}')
    return data if isinstance(data,dict) else rows

def clean(row,source):
    if not isinstance(row,dict): raise ValueError('Row must be an object')
    if str(row.get('type','')).lower() not in {'sail','sailboat','sailing yacht'}: return None
    b={}
    for k in TEXTS:
        v=row.get(k)
        if isinstance(v,(str,int,float)) and not isinstance(v,bool): b[k]=str(v).strip()[:4000]
    for k in NUMS:
        v=row.get(k)
        if isinstance(v,(int,float)) and not isinstance(v,bool) and 0<=v<1e10: b[k]=v
    for k in ('year','engineYear','mainYear','headYear'):
        if k in b and (int(b[k])!=b[k] or not 1800<=b[k]<=dt.date.today().year+1): b.pop(k)
        elif k in b: b[k]=int(b[k])
    if not b.get('model') or not canon(b.get('url')) or not urlsplit(b['url']).path.strip('/') or b.get('country') not in COUNTRIES: raise ValueError('Sailboat requires model, valid HTTPS listing URL and allowed country')
    if source['country']!='All five' and b['country']!=source['country']: return None
    if 'price' in b and row.get('currency')!='EUR': raise ValueError('price must explicitly be EUR; original SEK optional')
    if 'loa' in b and not 2<=b['loa']<=100: raise ValueError('loa must be metres')
    for k in ('url','source','photo'):
        if k in b and not https(b[k]): b.pop(k)
    b['vatStatus']=b.get('vatStatus') if b.get('vatStatus') in VAT else 'Unknown'
    b['status']=b.get('status') or 'Advertised in authorized feed'
    return b

def in_collection(b, limits):
    # Unknown values are kept for review; known out-of-range new boats are skipped.
    for value, lower, upper in [(b.get('price'),'priceMin','priceMax'),
                                (b['loa']/.3048 if b.get('loa') is not None else None,'lengthMinFt','lengthMaxFt'),
                                (b.get('year'),'yearMin','yearMax')]:
        if value is not None and ((limits.get(lower) is not None and value < limits[lower]) or (limits.get(upper) is not None and value > limits[upper])):
            return False
    return True

def listing_state(status):
    if re.search(r'under offer|reserved|pending',status or '',re.I): return 'reserved'
    if re.search(r'\b(sold|withdrawn|removed|expired|inactive|unavailable|not available|not for sale)\b',status or '',re.I): return 'removed'
    if re.search(r'unverified|unknown|unconfirmed|not reverified',status or '',re.I): return 'unverified'
    return 'available'

def source_key(source):
    return (canon(source.get('url')) or str(source.get('url') or source.get('feedUrl') or ''))+'|'+source.get('country','')

def migrate(data):
    checked={'https://www.blocket.se/mobility/item/21914423','https://www.blocket.se/mobility/item/27537369','https://www.blocket.se/mobility/item/27457606'}
    for b in data['ads']:
        if b.get('availability') in {'available','history','unverified'}:continue
        state=listing_state(b.get('status'))
        if state in {'removed','reserved'}:
            b['availability']='history'
            if state=='removed' and b.get('lastSeen'):b['soldDate']=b['lastSeen']
        elif canon(b.get('url')) in checked:
            b['availability']='available';b['lastSeen']=max(b.get('lastSeen') or '', '2026-12-07');b['status']='Advertised on Blocket'
        elif b.get('lastSeen') and b.get('id','').startswith('feed-') and canon(b.get('url')) and state=='available':
            b['availability']='available'
        else:b['availability']='unverified'

def update_availability(b,now):
    observations=list(b.get('observations',{}).values())
    active=[x for x in observations if x.get('state')=='available']
    if active:
        recent=max(active,key=lambda x:x.get('lastSeen') or '')
        if b.get('url') and b['url']!=recent['url']:
            b['alternateUrls']=list(dict.fromkeys([*b.get('alternateUrls',[]),b['url']]))
        b['url']=recent['url'];b['availability']='available';b['status']='Advertised in source'
        b['lastSeen']=max(x['lastSeen'] for x in active);b.pop('soldDate',None);b.pop('removedAt',None)
    elif observations:
        states={x.get('state') for x in observations}
        if 'unverified' in states:
            b['availability']='unverified';b['status']='Availability unverified';return
        b['availability']='history'
        if 'reserved' in states:
            b['status']='Under offer / reserved';b.pop('soldDate',None);b.pop('removedAt',None)
        else:
            b['status']='Sold (reported)' if any(re.search(r'\bsold\b',x.get('status',''),re.I) for x in observations) else 'Listing removed / no longer found'
            if b.get('lastSeen'):b['soldDate']=b['lastSeen']
            b.setdefault('removedAt',now)

def merge(data,rows,source,now,complete=False):
    new=[];changed=0;seen=set();key=source_key(source)
    for incoming in rows:
        b=clean(incoming,source)
        if b is None:continue
        url=canon(b['url']);physical=b.get('physicalBoatId');seen.add(url);state=listing_state(b['status'])
        old=next((x for x in data['ads'] if canon(x.get('url'))==url or url in [canon(u) for u in x.get('alternateUrls',[])] or (physical and x.get('physicalBoatId')==physical)),None)
        if old is None:
            if not in_collection(b,data.get('config',{}).get('collection',{})):continue
            b['id']='feed-'+hashlib.sha256(url.encode()).hexdigest()[:20];b['firstSeen']=now;b['priceHistory']=[]
            if b.get('price') is not None:b['priceHistory'].append({'date':now,'price':b['price'],'kind':'Observed in feed'})
            data['ads'].append(b);old=b;new.append(b);changed+=1
        else:
            old_price=old.get('price');old_url=old.get('url')
            if old_url and canon(old_url)!=url:
                old['alternateUrls']=list(dict.fromkeys([*old.get('alternateUrls',[]),old_url]))
                if old.get('availability')=='available' and old.get('lastSeen') and not old.get('observations'):
                    old.setdefault('observations',{})['manual|'+canon(old_url)]={'url':old_url,'state':'available','lastSeen':old['lastSeen'],'status':'Manual observation','sourceKey':'manual'}
            old.update(b)
            if 'price' in b and b['price']!=old_price:old.setdefault('priceHistory',[]).append({'date':now,'price':b['price'],'kind':'Observed in feed'});changed+=1
        obs=old.setdefault('observations',{})
        for k in list(obs):
            if obs[k].get('sourceKey')=='manual' and canon(obs[k]['url'])==url:del obs[k]
        ident=key+'|'+url;prev=obs.get(ident,{})
        obs[ident]={'url':b['url'],'sourceKey':key,'state':state,'status':b['status'],'lastSeen':now if state=='available' else prev.get('lastSeen') or old.get('lastSeen')}
        update_availability(old,now)
    if complete:
        for old in data['ads']:
            touched=False
            for obs in old.get('observations',{}).values():
                if obs.get('sourceKey')==key and obs.get('state')=='available' and canon(obs.get('url')) not in seen:
                    obs['state']='removed';obs['status']='Missing from complete source snapshot';touched=True
            if touched:update_availability(old,now)
    return new,changed

def matches(b,a):
    if b.get('availability')!='available' or not canon(b.get('url')): return False
    if b.get('country') not in a.get('countries',[]): return False
    for v,l,h in [(b.get('price'),'priceMin','priceMax'),(b['loa']/.3048 if b.get('loa') is not None else None,'lengthMinFt','lengthMaxFt'),(b.get('year'),'yearMin','yearMax')]:
        if (a.get(l) is not None or a.get(h) is not None) and v is None:return False
        if v is not None and ((a.get(l) is not None and v<a[l]) or (a.get(h) is not None and v>a[h])):return False
    return True

def send_email(boats):
    settings={k:os.environ.get(k,'') for k in ('SMTP_HOST','SMTP_PORT','SMTP_USER','SMTP_PASSWORD','ALERT_TO','ALERT_FROM')}
    if not all(settings[k] for k in ('SMTP_HOST','SMTP_USER','SMTP_PASSWORD','ALERT_TO')): raise RuntimeError('SMTP secrets missing; pending alerts retained')
    msg=EmailMessage();msg['From']=settings['ALERT_FROM'] or settings['SMTP_USER'];msg['To']=settings['ALERT_TO'];msg['Subject']=f'Venevahti: {len(boats)} new matching yacht(s)'
    msg.set_content('\n\n'.join(f"{b['model']} | {b.get('year','Unknown')} | EUR {b.get('price','Unknown')} | {b.get('country','Unknown')}\n{b.get('url','')}" for b in boats))
    port=int(settings['SMTP_PORT'] or 587); ctx=ssl.create_default_context()
    if port==465:
        with smtplib.SMTP_SSL(settings['SMTP_HOST'],port,timeout=30,context=ctx) as s: s.login(settings['SMTP_USER'],settings['SMTP_PASSWORD']);s.send_message(msg)
    else:
        with smtplib.SMTP(settings['SMTP_HOST'],port,timeout=30) as s: s.ehlo();s.starttls(context=ctx);s.ehlo();s.login(settings['SMTP_USER'],settings['SMTP_PASSWORD']);s.send_message(msg)

def run(root,fetcher=fetch,mailer=send_email,now=None):
    now=now or dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds').replace('+00:00','Z')
    data=read_data(root);migrate(data);sources=json.loads((root/'sources.json').read_text()); alerts=json.loads((root/'alerts.json').read_text()); data['sources']=sources; data['alerts']=alerts
    config_path=root/'config.json'
    if config_path.exists(): data['config']=json.loads(config_path.read_text())
    results=[];new=[];changes=0;ok=0;enabled=0
    for s in sources:
        result={'url':s.get('url'),'country':s.get('country')}
        if s.get('mode')!='json' or s.get('authorized') is not True: result['message']='Manual search only';results.append(result);continue
        enabled+=1
        try:
            payload=fetcher(s.get('feedUrl'))
            rows=payload.get('boats') if isinstance(payload,dict) else payload
            if not isinstance(rows,list):raise ValueError('Invalid rows')
            complete=s.get('completeSnapshot') is True and isinstance(payload,dict) and payload.get('complete') is True
            for row in rows:clean(row,s)
            n,c=merge(data,rows,s,now,complete=complete);new.extend(n);changes+=c;ok+=1;result['message']=f'Success: {len(rows)} feed rows, {len(n)} new boats, {c} new or price changes'
        except Exception as e: result['message']=f'Feed failed: {type(e).__name__}; existing records retained';print(result['message'],file=sys.stderr)
        results.append(result)
    # Only complete validated snapshots can infer removal; this is not proof of sale.
    if ok:data['reviewDate']=now[:10]
    msg=f'{ok}/{enabled} automatic feeds succeeded; {len(new)} new boats, {changes-len(new)} price changes' if enabled else 'No automatic feeds configured; marketplace links remain manual.'
    data['refresh']={'lastRun':now,'sources':results,'message':msg}
    pending=data.get('pendingAlertIds',[])
    if alerts.get('enabled'):
        pending=list(dict.fromkeys([*pending,*[b['id'] for b in new if matches(b,alerts)]]));boats=[b for b in data['ads'] if b['id'] in pending and matches(b,alerts)];pending=[b['id'] for b in boats]
        if boats:
            try:mailer(boats);pending=[];data['refresh']['email']='Sent matching new-boat alert'
            except Exception as e:data['refresh']['email']='Delivery failed or not configured; will retry';print(f'Email failed: {type(e).__name__}',file=sys.stderr)
    else: pending=[]
    data['pendingAlertIds']=pending;write_data(root,data);print(msg);return data

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=ROOT);args=p.parse_args();run(args.root)
