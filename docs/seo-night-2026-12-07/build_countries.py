import json,re,html
E=html.escape
d=json.load(open('forbes_all.json'))['personList']['personsLists']
d=[p for p in d if p.get('finalWorth',0)>=1000 and p.get('countryOfCitizenship')]
d.sort(key=lambda p:-p['finalWorth'])
ASOF="7 December 2026"; MOD="2026-12-07T02:00:00+00:00"
def b(v): return f"${v/1000:,.1f}B"
rows=json.load(open('backup-countly-richest-countries.json'))
ups=[]
for r in rows:
    c=re.search(r'richest-people-in-(.+?)-2026',r['slug']).group(1).replace('-',' ').title()
    L=[p for p in d if p['countryOfCitizenship']==c]
    if not L: continue
    n=len(L); top=L[:10]; p1=L[0]
    world_rank=d.index(p1)+1
    tr=''.join(f"<tr><td>{i+1}</td><td>{E(p['personName'])}</td><td>{b(p['finalWorth'])}</td><td>{E(p.get('source') or '')}</td><td>#{d.index(p)+1}</td></tr>" for i,p in enumerate(top))
    tot=sum(p['finalWorth'] for p in L)/1000
    box=(f'<div class="cn-note" role="note" id="live-update"><b>Updated {ASOF} — latest Forbes real-time figures</b>'
         f'<p>{E(c)} has <strong>{n} billionaire{"s" if n!=1 else ""}</strong> on the Forbes Real-Time Billionaires list today, worth about <strong>${tot:,.1f} billion</strong> combined. '
         f'The richest is <strong>{E(p1["personName"])}</strong> ({E(p1.get("source") or "")}) with <strong>{b(p1["finalWorth"])}</strong>, #{world_rank} in the world.</p>'
         f'<div class="table-wrap"><table class="cn-rich"><thead><tr><th>#</th><th>Name</th><th>Net worth</th><th>Source</th><th>World rank</th></tr></thead><tbody>{tr}</tbody></table></div>'
         f'<p><small>Source: <a href="https://www.forbes.com/real-time-billionaires/" rel="nofollow">Forbes Real-Time Billionaires</a>, retrieved {ASOF}. The longer profiles further down this page were written from an earlier snapshot (mid-2026), so their figures can differ from today\'s; the table above is the current one. See also the <a href="/richest-people-in-the-world-2026-net-worth-rankings-trends">world top 25</a>.</small></p></div>')
    qa=(f'<p class="quick-answer"><strong>Quick answer:</strong> As of {ASOF}, {E(p1["personName"])} is the richest person in {E(c)} with {b(p1["finalWorth"])} (Forbes real-time). '
        + (f'Next are {E(L[1]["personName"])} ({b(L[1]["finalWorth"])})' + (f' and {E(L[2]["personName"])} ({b(L[2]["finalWorth"])})' if n>2 else '') + '.' if n>1 else '') + '</p>')
    body=r['body_html']
    body=re.sub(r'<!-- ab-boost -->.*?<!-- /ab-boost -->','',body,count=1,flags=re.S)
    body=f'<!-- ab-boost -->{qa}<!-- /ab-boost -->\n{box}\n'+body
    md=f"Richest people in {c} (Dec 2026): {p1['personName']} leads at {b(p1['finalWorth'])}. {n} billionaires, live Forbes ranking updated {ASOF}."
    if len(md)>160: md=f"Richest people in {c} (Dec 2026): {p1['personName']} leads at {b(p1['finalWorth'])}. Forbes real-time ranking, {ASOF}."
    ans=f"As of {ASOF}, {p1['personName']} is the richest person in {c}, with a net worth of {b(p1['finalWorth'])} on the Forbes Real-Time Billionaires list."
    ans2=f"{c} has {n} billionaire{'s' if n!=1 else ''} on the Forbes Real-Time Billionaires list as of {ASOF}."
    def fixq(q):
        ql=q.lower()
        if 'richest' in ql and ('who is' in ql or 'who\'s' in ql): return ans
        if 'how many billionaires' in ql: return ans2
        return None
    faq=json.loads(r['faq']) if r.get('faq') else []
    for f in faq:
        a=fixq(f.get('q','')); 
        if a: f['a']=a
    sch=json.loads(r['schema']) if r.get('schema') else None
    if sch:
        for g in sch.get('@graph',[]):
            if g.get('@type')=='Article': g['dateModified']=MOD; g['description']=md
            if g.get('@type')=='FAQPage':
                for q in g.get('mainEntity',[]):
                    a=fixq(q.get('name',''))
                    if a: q['acceptedAnswer']['text']=a
    # fix FAQ answers inside body too
    for f in faq:
        pass
    ups.append(dict(id=r['id'],body_html=body,meta_description=md,excerpt=md,faq=json.dumps(faq,ensure_ascii=False),schema=json.dumps(sch,ensure_ascii=False) if sch else r['schema']))
json.dump(ups,open('new-countries.json','w'),ensure_ascii=False)
print(len(ups)); print(ups[5]['meta_description']); print(ups[5]['body_html'][:1500])
