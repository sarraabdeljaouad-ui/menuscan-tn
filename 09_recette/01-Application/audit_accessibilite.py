"""Audit d'accessibilité (contrôles finaux) : règles WCAG 2.1 A et AA d'axe-core sur les 15 écrans de la démonstration.

Préalable : les deux applications lancées (ports 8501 et 8502) sur la base de démonstration, `pip install playwright`,
`playwright install chromium`, `npm i axe-core@4`.
Usage : python audit_accessibilite.py resultat.json [chemin de axe.min.js]
"""
import json, sys
from playwright.sync_api import sync_playwright
AXE = open(sys.argv[2] if len(sys.argv) > 2 else "node_modules/axe-core/axe.min.js", encoding="utf-8").read()
def wait(p,t=15):
    p.wait_for_timeout(1500)
    try: p.wait_for_selector('[data-testid="stStatusWidget"]',state="detached",timeout=t*1000)
    except Exception: pass
    p.wait_for_timeout(2000)
def audit(p,name,res):
    p.add_script_tag(content=AXE)
    r=p.evaluate("""async()=>{const r=await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa']},resultTypes:['violations']});
      return r.violations.map(v=>({id:v.id,impact:v.impact,help:v.help,n:v.nodes.length,ex:v.nodes.slice(0,3).map(x=>x.target.join(' ')+' :: '+(x.failureSummary||'').slice(0,200))}))}""")
    res[name]=r
with sync_playwright() as pw:
    b=pw.chromium.launch()
    res={}
    m=b.new_page(viewport={"width":390,"height":844})
    m.goto("http://localhost:8501/?table=TBL00315"); wait(m); audit(m,"client_menu",res)
    m.goto("http://localhost:8501/?table=TBL00315&lang=ar"); wait(m); audit(m,"client_menu_ar",res)
    for ident,label in [("gerant","Gérant · formule Pro"),("serveur","Serveur"),("succes","Succès client")]:
        ctx=b.new_context(viewport={"width":1440,"height":900}); p=ctx.new_page()
        p.goto("http://localhost:8502/connexion"); wait(p)
        if ident=="gerant": audit(p,"equipe_connexion",res)
        p.get_by_role("button",name=label).first.click(); wait(p)
        links=p.locator('[data-testid="stSidebarNavLink"]').all()
        names=[l.inner_text().strip() for l in links]
        for i,n in enumerate(names):
            try:
                p.locator('[data-testid="stSidebarNavLink"]').nth(i).click(); wait(p); audit(p,f"{ident}:{n}",res)
            except Exception as e: res[f"{ident}:{n}"]=[{"id":"ERREUR","impact":"","help":str(e)[:100],"n":0,"ex":[]}]
        ctx.close()
    b.close()
json.dump(res,open(sys.argv[1],"w"),ensure_ascii=False,indent=1)
from collections import Counter
c=Counter(); pages=Counter()
for k,v in res.items():
    for x in v: c[(x['id'],x['impact'],x['help'])]+=x['n']; pages[x['id']]+=1
print(len(res),"pages")
for (i,imp,h),n in c.most_common(): print(f"{i:28} {imp:9} {n:4} éléments, {pages[i]:2} pages · {h}")
