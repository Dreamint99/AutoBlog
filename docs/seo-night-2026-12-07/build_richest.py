import json,collections,html
d=json.load(open('forbes.json'))['personList']['personsLists']
E=html.escape
def b(v): return f"${v/1000:,.1f}B"
top=d[:25]; t10=sum(p['finalWorth'] for p in d[:10])/1e6
asof="7 December 2026"
ind=collections.Counter(p['industries'][0] for p in d[:25] if p.get('industries'))
cty=collections.Counter(p['countryOfCitizenship'] for p in d[:25])
women=[p for p in d[:100] if p.get('gender')=='F']
rows=''.join(f"<tr><td>{p['rank']}</td><td>{E(p['personName'])}</td><td>{b(p['finalWorth'])}</td><td>{E(p.get('source') or '')}</td><td>{E(p.get('countryOfCitizenship') or '')}</td></tr>" for p in top)
m,bz=d[0],d[1]
gap=(m['finalWorth']-bz['finalWorth'])/1000
tech10=sum(1 for p in d[:10] if p.get('industries') and p['industries'][0]=='Technology')
us10=sum(1 for p in d[:10] if p['countryOfCitizenship']=='United States')
body=f"""<div class="key-takeaways"><h2>Key takeaways</h2><ul>
<li>{E(m['personName'])} is the richest person in the world with {b(m['finalWorth'])}, per the Forbes Real-Time Billionaires list on {asof}.</li>
<li>{E(bz['personName'])} is second at {b(bz['finalWorth'])} — {E(m['personName'])} leads by about ${gap:,.0f} billion.</li>
<li>The top 10 together hold about ${t10:.2f} trillion; {tech10} of the 10 made their fortunes in technology and {us10} are US citizens.</li>
<li>{len(women)} of the 100 richest people are women; the richest woman is {E(women[0]['personName'])} ({b(women[0]['finalWorth'])}).</li>
</ul></div>
<p>This is the list of the <strong>richest people in the world</strong> as of {asof}, taken directly from the <a href="https://www.forbes.com/real-time-billionaires/" rel="nofollow">Forbes Real-Time Billionaires</a> data. Net worth moves with share prices every trading day, so figures below are a snapshot, not a forecast. All values are in US dollars.</p>
<h2>Top 25 richest people in the world (December 2026)</h2>
<div class="table-wrap"><table><thead><tr><th>Rank</th><th>Name</th><th>Net worth</th><th>Source of wealth</th><th>Citizenship</th></tr></thead><tbody>{rows}</tbody></table></div>
<p><em>Source: Forbes Real-Time Billionaires, retrieved {asof}. "&amp; family" means Forbes counts the fortune as shared by a family.</em></p>
<h2>Who leads, and by how much</h2>
<p>{E(m['personName'])} ({E(m.get('source'))}) is first with {b(m['finalWorth'])}. That is more than {m['finalWorth']/bz['finalWorth']:.1f}× the fortune of the number-two, {E(bz['personName'])} ({E(bz.get('source'))}, {b(bz['finalWorth'])}). Google co-founders {E(d[2]['personName'])} ({b(d[2]['finalWorth'])}) and {E(d[3]['personName'])} ({b(d[3]['finalWorth'])}) are third and fourth, ahead of {E(d[4]['personName'])} ({b(d[4]['finalWorth'])}).</p>
<h2>By industry and country (top 25)</h2>
<ul>{''.join(f'<li>{E(k)}: {v} people</li>' for k,v in ind.most_common())}</ul>
<ul>{''.join(f'<li>{E(k)}: {v}</li>' for k,v in cty.most_common())}</ul>
<h2>Richest women in the world (top 5)</h2>
<ol>{''.join(f"<li>{E(p['personName'])} — {b(p['finalWorth'])} ({E(p.get('source') or '')}, {E(p['countryOfCitizenship'])})</li>" for p in women[:5])}</ol>
<h2>Related rankings on Countly</h2>
<ul><li><a href="/top-100-richest-people-in-united-states-2026">Top 100 richest people in the United States</a></li>
<li><a href="/richest-people-asia-2026-net-worth-rankings-top-10-per-country">Richest people in Asia</a></li>
<li><a href="/top-11-richest-people-in-saudi-arabia-2026">Richest people in Saudi Arabia</a></li>
<li><a href="/richest-families-2026-ultimate-top-10-dynasties-ranked">Richest families in the world</a></li></ul>
<h3>How this list is made</h3>
<p>Countly copies the rank, net worth, source and citizenship fields from Forbes' real-time list on the date shown and does not estimate any figure itself. Forbes values public stakes at market prices and private assets from its own estimates; Bloomberg's Billionaires Index uses a different method, so its numbers can differ. We refresh this page when the order of the top 10 changes.</p>"""
faq=[{"q":"Who is the richest person in the world right now?","a":f"{m['personName']}, with a net worth of {b(m['finalWorth'])} on the Forbes Real-Time Billionaires list on {asof}."},
{"q":"Who are the top 5 richest people in the world?","a":"; ".join(f"{p['rank']}. {p['personName']} ({b(p['finalWorth'])})" for p in d[:5])+f" — Forbes real-time data, {asof}."},
{"q":"Who is the richest woman in the world?","a":f"{women[0]['personName']} ({women[0].get('source')}), worth {b(women[0]['finalWorth'])} on {asof}, per Forbes."},
{"q":"How much do the 10 richest people own together?","a":f"About ${t10:.2f} trillion combined on {asof} (Forbes real-time)."}]
body+="<section class='faq'><h2>Frequently asked questions</h2>"+''.join(f"<div class='faq-item'><h3>{E(f['q'])}</h3><p>{E(f['a'])}</p></div>" for f in faq)+"</section>"
title="Richest People in the World 2026: Top 25 Live Forbes Ranking"
mt="Richest People in the World (Dec 2026): Top 25 by Net Worth"
md=f"{m['personName']} leads at {b(m['finalWorth'])}, then {bz['personName']} and {d[2]['personName']}. Top 25 richest people in the world, Forbes real-time data, {asof}."
mod="2026-12-07T01:30:00+00:00"
schema={"@context":"https://schema.org","@graph":[{"@type":"Article","headline":title,"description":md,"image":"https://countly.net/card/richest-people-in-the-world-2026-net-worth-rankings-trends?v=3","datePublished":"2026-11-07T10:08:51.386835+00:00","dateModified":mod,"author":{"@type":"Organization","name":"Countly"},"publisher":{"@type":"Organization","name":"Countly"},"citation":"https://www.forbes.com/real-time-billionaires/"},
{"@type":"FAQPage","mainEntity":[{"@type":"Question","name":f["q"],"acceptedAnswer":{"@type":"Answer","text":f["a"]}} for f in faq]}]}
import re
wc=len(re.sub('<[^>]+>',' ',body).split())
out=dict(title=title,meta_title=mt,meta_description=md,excerpt=md,body_html=body,faq=json.dumps(faq,ensure_ascii=False),schema=json.dumps(schema,ensure_ascii=False),word_count=wc,reading_time=max(1,wc//220),tags=json.dumps(["richest people in the world","top 10 richest people","forbes real-time billionaires","richest person in the world","billionaires 2026"]))
json.dump(out,open('new-922637ae7b91.json','w'),ensure_ascii=False)
print(len(md),len(mt),wc); print(md)
