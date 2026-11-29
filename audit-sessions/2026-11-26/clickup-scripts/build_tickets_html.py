# -*- coding: utf-8 -*-
import os, json, re, html, urllib.request
TOKEN=os.environ["CU_TOKEN"]

TICKETS=[
 ("z8zyy1ujwy","Urgent",["evidence/ev_cert.jpg"]),
 ("z8zyy1ujz7","Urgent",["evidence/ev_tour.jpg"]),
 ("z8zyy1uk1b","Urgent",["evidence/ev_wall.jpg"]),
 ("z8zyy1uk1u","High",["evidence/ev_trialprem.jpg","evidence/ev_congrats.jpg"]),
 ("z8zyy1uqng","High",["evidence/ev_notif.jpg"]),
 ("z8zyy1ur0r","High",["evidence/ev_location.jpg"]),
 ("z8zyy1urae","High",["evidence/ev_newcourses.jpg"]),
 ("z8zyy1urd5","Normal",["routine-section-shot.jpeg"]),
]

def fetch(tid):
    d=json.load(urllib.request.urlopen(urllib.request.Request(
        f"https://api.clickup.com/api/v2/task/{tid}?include_markdown_description=true",
        headers={"Authorization":TOKEN})))
    return d.get("name",""), (d.get("markdown_description") or "")

def esc(s): return html.escape(s)

def inline(s):
    # strip images first
    s=re.sub(r'!\[[^\]]*\]\([^)]*\)','',s)
    s=esc(s)
    s=re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', s)
    s=re.sub(r'`([^`]+)`', r'<code>\1</code>', s)
    # de-escape markdown backslash-escapes ClickUp added (\_  \-  etc.)
    s=re.sub(r'\\([_*\-#.()\[\]])', r'\1', s)
    return s

def md_to_html(md):
    lines=md.split("\n")
    out=[]; i=0; n=len(lines)
    def flush_list(buf,tag):
        if buf:
            out.append(f"<{tag}>"+"".join(f"<li>{inline(x)}</li>" for x in buf)+f"</{tag}>")
    while i<n:
        ln=lines[i].rstrip()
        # skip pure-image lines / blanks
        if re.fullmatch(r'\s*!\[[^\]]*\]\([^)]*\)\s*', ln) or ln.strip()=="":
            i+=1; continue
        # table block
        if ln.lstrip().startswith("|"):
            tbl=[]
            while i<n and lines[i].lstrip().startswith("|"):
                tbl.append(lines[i].strip()); i+=1
            rows=[r for r in tbl if not re.fullmatch(r'\|[\s:|-]+\|', r)]
            thtml=["<div class='tblwrap'><table>"]
            for ri,r in enumerate(rows):
                cells=[c.strip() for c in r.strip("|").split("|")]
                tag="th" if ri==0 else "td"
                thtml.append("<tr>"+"".join(f"<{tag}>{inline(c)}</{tag}>" for c in cells)+"</tr>")
            thtml.append("</table></div>")
            out.append("".join(thtml)); continue
        # heading
        m=re.match(r'^(#{1,4})\s+(.*)$', ln)
        if m:
            out.append(f"<h3 class='sec'>{inline(m.group(2))}</h3>"); i+=1; continue
        # unordered list
        if re.match(r'^\s*[*-]\s+', ln):
            buf=[]
            while i<n and re.match(r'^\s*[*-]\s+', lines[i]):
                buf.append(re.sub(r'^\s*[*-]\s+','',lines[i].rstrip())); i+=1
            flush_list(buf,"ul"); continue
        # ordered list
        if re.match(r'^\s*\d+\.\s+', ln):
            buf=[]
            while i<n and re.match(r'^\s*\d+\.\s+', lines[i]):
                buf.append(re.sub(r'^\s*\d+\.\s+','',lines[i].rstrip())); i+=1
            flush_list(buf,"ol"); continue
        # paragraph
        out.append(f"<p>{inline(ln)}</p>"); i+=1
    return "\n".join(out)

PRC={"Urgent":("#B8304B","#FAE3E8","#F0D2DA"),"High":("#9A6A06","#FAEFD3","#EFE0B8"),
     "Normal":("#354894","#E7EAF6","#CfD6EE")}

cards=[]
for idx,(tid,prio,imgs) in enumerate(TICKETS,1):
    name,md=fetch(tid)
    name_clean=re.sub(r'^\[[^\]]*\]\[[^\]]*\]\s*','',name)  # drop [PROD][APP] prefix for display
    tag_prefix=re.match(r'^(\[[^\]]*\]\[[^\]]*\](?:\[[^\]]*\])?)', name)
    tagp=tag_prefix.group(1) if tag_prefix else ""
    body=md_to_html(md)
    pc,pbg,pbd=PRC[prio]
    shots="".join(f"<a href='{im}' target='_blank'><img src='{esc(im)}' alt='screenshot {k+1}'></a>" for k,im in enumerate(imgs))
    cards.append(f"""
<section class="ticket" id="t{idx}">
  <div class="thead">
    <div class="tnum">{idx}</div>
    <div class="tmeta">
      <div class="ttags">{esc(tagp)}</div>
      <h2>{inline(re.sub(r'^\[[^\]]*\]\[[^\]]*\](?:\[[^\]]*\])?:?\s*','',name))}</h2>
      <div class="trow">
        <span class="prio" style="color:{pc};background:{pbg};border-color:{pbd}">{prio}</span>
        <a class="cu" href="https://app.clickup.com/t/{tid}" target="_blank">Open in ClickUp ↗</a>
      </div>
    </div>
  </div>
  <div class="tbody">
    <div class="shot">{shots}</div>
    <div class="desc">{body}</div>
  </div>
</section>""")

toc="".join(f"<li><a href='#t{i}'>{i}. {esc(re.sub(chr(94)+r'\[[^\]]*\]\[[^\]]*\](?:\[[^\]]*\])?:?\s*','',fetch(tid)[0]))}</a></li>" for i,(tid,_,_) in enumerate(TICKETS,1))

page=f"""<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Shikho UX Audit — Sprint 10 tickets</title>
<style>
:root{{color-scheme:light;--ground:#F9F8F5;--paper:#FFFFFF;--sunken:#F1EFEA;--ink:#1A1D26;--ink2:#4B5060;--ink3:#7C8090;--line:#E3E0D8;--line2:#EEECE6;--navy:#354894;--magenta:#C2257F;}}
*{{box-sizing:border-box}}
body{{background:var(--ground);color:var(--ink);margin:0;font:16px/1.6 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"Noto Sans Bengali",Helvetica,Arial,sans-serif}}
.wrap{{max-width:1040px;margin:0 auto;padding:40px 22px 90px}}
.kicker{{color:var(--magenta);font-weight:700;letter-spacing:.08em;text-transform:uppercase;font-size:12.5px;margin:0 0 8px}}
h1{{font-size:30px;margin:0 0 6px}}
.lead{{color:var(--ink2);margin:0 0 26px}}
.toc{{background:var(--paper);border:1px solid var(--line);border-radius:14px;padding:16px 20px;margin:0 0 34px}}
.toc h4{{margin:0 0 10px;color:var(--ink3);font-size:12.5px;text-transform:uppercase;letter-spacing:.05em}}
.toc ol{{margin:0;padding-left:20px}} .toc li{{margin:5px 0}}
.toc a{{color:var(--navy);text-decoration:none}} .toc a:hover{{text-decoration:underline}}
.ticket{{background:var(--paper);border:1px solid var(--line);border-radius:16px;padding:0;margin:0 0 26px;overflow:hidden}}
.thead{{display:flex;gap:16px;align-items:flex-start;padding:22px 24px 18px;border-bottom:1px solid var(--line2);background:linear-gradient(180deg,#FCFBF9,#FFFFFF)}}
.tnum{{flex:none;width:34px;height:34px;border-radius:9px;background:var(--navy);color:#fff;font-weight:700;display:flex;align-items:center;justify-content:center;font-size:16px}}
.tmeta{{flex:1}}
.ttags{{color:var(--ink3);font-size:12px;font-family:ui-monospace,Menlo,Consolas,monospace;margin-bottom:3px}}
.tmeta h2{{font-size:19px;line-height:1.3;margin:0 0 10px;color:var(--ink)}}
.trow{{display:flex;align-items:center;gap:12px;flex-wrap:wrap}}
.prio{{font-size:12px;font-weight:700;padding:3px 11px;border-radius:999px;border:1px solid}}
.cu{{color:var(--magenta);text-decoration:none;font-size:13.5px;font-weight:600}} .cu:hover{{text-decoration:underline}}
.tbody{{display:flex;gap:26px;align-items:flex-start;padding:22px 24px 26px;flex-wrap:wrap}}
.shot{{flex:none;width:250px;display:flex;flex-direction:column;gap:12px}}
.shot img{{width:100%;border:1px solid var(--line);border-radius:12px;display:block}}
.desc{{flex:1;min-width:300px}}
.desc h3.sec{{font-size:14px;text-transform:uppercase;letter-spacing:.04em;color:var(--navy);margin:18px 0 8px}}
.desc h3.sec:first-child{{margin-top:0}}
.desc p{{margin:0 0 10px}}
.desc ul,.desc ol{{margin:6px 0 12px;padding-left:22px}} .desc li{{margin:5px 0}}
.desc code{{background:var(--sunken);border:1px solid var(--line2);border-radius:5px;padding:1px 6px;font-size:13px;font-family:ui-monospace,Menlo,Consolas,monospace}}
.tblwrap{{overflow-x:auto;margin:10px 0}}
.desc table{{border-collapse:collapse;width:100%;border:1px solid var(--line);border-radius:10px;font-size:13px;min-width:520px}}
.desc th,.desc td{{border-bottom:1px solid var(--line2);padding:8px 11px;text-align:left;vertical-align:top}}
.desc th{{background:var(--sunken);color:var(--ink2);font-size:11.5px;text-transform:uppercase;letter-spacing:.03em}}
.desc tr:last-child td{{border-bottom:none}}
.foot{{color:var(--ink3);font-size:13px;margin-top:30px;border-top:1px solid var(--line);padding-top:14px}}
</style></head>
<body><div class="wrap">
<p class="kicker">Shikho SuperApp · Sprint 10</p>
<h1>UX Audit — tickets</h1>
<p class="lead">Eight tickets filed from the UX audit. Each shows its title, the evidence screenshot, and the full description.</p>
<div class="toc"><h4>Tickets</h4><ol>{toc}</ol></div>
{''.join(cards)}
<p class="foot">Generated {__import__('datetime').date.today().isoformat()} · board list 901820156009 · tag “sprint 10”. Click a screenshot to open it full size, or “Open in ClickUp”.</p>
</div></body></html>"""

out="/home/shikho/Explore/shikho-ux-audit/proto/audit-tickets.html"
open(out,"w",encoding="utf-8").write(page)
print("WROTE", out, len(page), "bytes,", len(TICKETS), "tickets")
