"""Generate profile cards from GitHub's anonymous public calendar and repo API."""
import re, math
from datetime import date, timedelta
from urllib.request import Request, urlopen
from update_metrics import ROOT, USER, fetch_public_repos, summarize, escape

def calendar():
    req=Request(f'https://github.com/users/{USER}/contributions', headers={'User-Agent':'Mozilla/5.0 (compatible; profile-dashboard)', 'Accept-Language':'en-US'})
    with urlopen(req,timeout=30) as res:
        html=res.read().decode()
    cells={re.search(r'id="([^"]+)"',tag)[1]:re.search(r'data-date="([^"]+)"',tag)[1] for tag in re.findall(r'<td\b[^>]*data-date="[^"]+"[^>]*>',html)}
    days={}
    for key,count in re.findall(r'<tool-tip\b[^>]*\bfor="([^"]+)"[^>]*>\s*(No|[0-9,]+) contributions? on',html):
        if key in cells:
            days[cells[key]]=0 if count=='No' else int(count.replace(',',''))
    return sorted(days.items())

def stats(days):
    days=days[-365:]
    if len(days)!=365 or any(date.fromisoformat(b[0])-date.fromisoformat(a[0])!=timedelta(days=1) for a,b in zip(days,days[1:])):
        raise ValueError('Incomplete public contribution calendar')
    vals=[x[1] for x in days]
    run=best=0
    for v in vals[:365 if vals[-1] else 364]:
        run=run+1 if v else 0
        best=max(run,best)
    return vals,run,best

mint='#54e4bc'
blue='#85baff'
gold='#ffcf75'
white='#f1f6ff'
gray='#acc0d7'
def t(x,y,s,n=13,c=white,w=500,a='start'):
    return f'<text x="{x}" y="{y}" text-anchor="{a}" font-size="{n}" fill="{c}" font-weight="{w}">{escape(str(s))}</text>'
def box(x,y,w,h,c,r=4):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{c}"/>'
def path(d,c,extra=''):
    return f'<path d="{d}" fill="{c}" {extra}/>'
def save(name,width,height,title,body):
    svg=f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img"><title>{escape(title)}</title>
<style>.snake{{stroke-dasharray:52 840}}text{{font-family:Inter,Segoe UI,Arial,sans-serif}}@media(prefers-reduced-motion:no-preference){{.snake{{stroke-dasharray:52 840;animation:trail 14s linear infinite}}@keyframes trail{{from{{stroke-dashoffset:52}}to{{stroke-dashoffset:-840}}}}.grow{{animation:rise 1.2s ease-out backwards}}@keyframes rise{{from{{transform:translateY(9px);opacity:.1}}}}.glow{{animation:light 4s ease-in-out infinite alternate}}@keyframes light{{to{{opacity:.38}}}}.trace{{stroke-dasharray:18 180;animation:move 12s linear infinite}}@keyframes move{{to{{stroke-dashoffset:-396}}}}}}@media(prefers-color-scheme:light){{rect[fill="#0e1929"]{{fill:#f1f6fc}}text[fill="#f1f6ff"]{{fill:#102237}}text[fill="#acc0d7"]{{fill:#40546b}}text[fill="#54e4bc"]{{fill:#00775c}}text[fill="#85baff"]{{fill:#2157a2}}text[fill="#ffcf75"]{{fill:#8c5500}}circle[fill="#121f32"]{{fill:#ffffff;stroke:#d5e1ec}}rect[fill="#253850"]{{fill:#d5e1ec}}}} </style>
{box(0,0,width,height,'#0e1929',15)}{body}</svg>'''
    (ROOT/'assets'/f'{name}.svg').write_text(svg+'\n',encoding='utf8')

def draw(days,repos):
    vals,now,best=stats(days)
    day=date.fromisoformat(days[-1][0])
    stamp=day.strftime('%d %b %Y')
    info=summarize(repos)
    # A continuous serpentine route visits all 84 days, oldest first.
    b=t(22,30,'$ git activity',17,mint,700)+t(827,30,'Last 12 weeks',13,gray,500,'end')
    points=[]
    for i,v in enumerate(vals[-84:]):
        col,row=divmod(i,7)
        x=27+col*21
        y=57+(6-row if col%2 else row)*17
        points.append(f'{x},{y}')
        color=['#243850','#285b72','#278d88','#54e4bc','#ffcf75'][sum(v>=k for k in (1,5,15,40))]
        b+=box(x-7,y-7,14,14,color,3)
    b+=f'<polyline points="{" ".join(points)}" fill="none" pathLength="840" stroke="#fff" stroke-linejoin="round" stroke-linecap="round" stroke-width="5" class="snake"/>'
    b+=t(301,69,'Last 28 days',14,gray)+t(301,109,f'{sum(vals[-28:]):,}',32,white,700)+t(301,145,f'Previous 28 days   {sum(vals[-56:-28]):,}',13,blue)
    groups=[sum(v for i,v in enumerate(vals) if (day-timedelta(days=364-i)).weekday()==j) for j in range(7)]
    b+=t(546,57,'Contributions by weekday · 365 days',13,gray)
    for i,v in enumerate(groups):
        x=548+40*i
        h=round(52*v/max(1,max(groups)))
        b+=box(x,135-h,27,h,blue if v!=max(groups) else mint)+t(x+13,156,['Mo','Tu','We','Th','Fr','Sa','Su'][i],11,gray,500,'middle')+t(x+13,128-h,v,11,white,500,'middle')
    save('rhythm',850,181,'Activity trail, rolling 28-day totals and weekday distribution',b)
    b=t(22,30,'GitHub activity',18)+t(398,29,stamp,12,gray,500,'end')
    for i,(v,label) in enumerate([(f'{sum(vals):,}','Contributions'),(sum(bool(x) for x in vals),'Active days'),(max(vals),'Peak day')]):
        x=22+136*i
        b+=t(x,73,v,29,[mint,blue,gold][i],700)+t(x,93,label,12,gray)
    b+=t(22,126,'Weekly contributions',13)+t(398,126,'52 weeks',12,gray,500,'end')
    weeks=[sum(vals[i:i+7]) for i in range(1,365,7)]
    for i,v in enumerate(weeks):
        h=round(76*v/max(1,max(weeks)),1)
        b+=f'<g class="grow" style="animation-delay:{i*12}ms">'+box(22+i*7.25,216-h,5.2,max(2,h),mint if i>=39 else '#538cd0',2)+'</g>'
    b+=t(22,244,'Rolling 365 days',12,gray)+t(398,244,'GitHub contributions',12,gray,500,'end')
    save('activity',420,264,'Contribution totals and weekly graph',b)
    b=t(22,30,'Contribution streaks',18)+t(398,29,'365 days',12,gray,500,'end')
    for i,(v,label,col) in enumerate([(now,'Current',mint),(best,'Longest',gold)]):
        x=111+198*i
        b+=f'<circle cx="{x}" cy="124" r="65" fill="#121f32" stroke="#243950" stroke-width="7"/><circle cx="{x}" cy="124" r="65" stroke="{col}" stroke-width="7" fill="none" stroke-linecap="round" stroke-dasharray="{408.4*v/max(best,1):.2f} 410" transform="rotate(-90 {x} 124)"/>'
        b+=t(x,128,v,38,col,700,'middle')+t(x,149,'day' if v==1 else 'days',13,gray,500,'middle')+t(x,219,label,15,white,600,'middle')
    b+=t(210,245,'A day counts with at least one contribution.',12,gray,500,'middle')
    save('streaks',420,264,'Current and longest contribution streaks',b)
    b=t(24,34,'Contribution skyline',20)+t(826,33,'Last 26 weeks   /   '+stamp,14,gray,500,'end')
    for i,v in enumerate(vals[-182:]):
        week,j=divmod(i,7)
        x=210+week*23-j*23
        y=116+week*4.3+j*10
        h=2+round(69*math.log1p(v)/math.log1p(max(1,max(vals))))
        col=['#2c425d','#308298','#36bda8',mint,gold][sum(v>=k for k in (1,5,15,40))]
        b+=f'<g class="grow" style="animation-delay:{week*30}ms"><title>{day-timedelta(days=181-i)} · {v}</title>'
        b+=path(f'M{x-21} {y-h+3}l22 4v{h}l-22 -4Z',col,'opacity=".55"')+path(f'M{x+1} {y-h+7}l21 -9v{h}l-21 9Z',col,'opacity=".32"')+path(f'M{x-21} {y-h+3}l21 -9 22 4 -21 9Z',col)+'</g>'
    for i in (0,5,10,15,20,25):
        b+=t(62+i*23,200+4.3*i,(day-timedelta(days=175-i*7)).strftime('%d %b'),11,gray)
    for i,(c,s) in enumerate(zip(['#2c425d','#308298','#36bda8',mint,gold],['0','1–4','5–14','15–39','40+'])):
        b+=box(24+i*72,295,11,11,c,2)+t(40+i*72,305,s,11,gray)
    save('skyline',850,324,'Daily contribution heights on a logarithmic scale',b)
    b=t(22,30,'Public repositories',18)+t(398,30,f"{info['total']} total",14,mint,600,'end')
    b+=t(22,57,f"{info['originals']} original repositories   /   {info['forks']} forks",13,gray)
    for i,(label,n) in enumerate(info['languages']):
        y=88+i*25
        b+=t(22,y,label,13)+box(143,y-10,209,9,'#253850')+box(143,y-10,209*n/max(x[1] for x in info['languages']),9,[blue,mint,gold,'#c3a5ff','#ff92aa','#8497b0'][i])+t(395,y,n,13,white,600,'end')
    b+=t(22,244,'Primary language per original public repository',12,gray)
    save('public-metrics',420,264,'Public repository counts by language',b)
    b=t(22,30,'GitHub achievements',18)+t(398,30,'4 badges',13,gold,600,'end')
    for i,(name,icon,col) in enumerate([('Pull Shark ×2','M-16 7Q-3 0 -5 -14Q8 -10 12 7M-18 10Q-10 6 0 10T18 10',blue),('Pair Extraordinaire','M-6 -10a6 6 0 1 0 .1 0M8 -8a5 5 0 1 0 .1 0M-17 12Q-7 -5 4 12M3 5Q11 -1 17 12',mint),('Quickdraw','M4 -16L-11 3H0L-4 16L12 -4H2Z',gold),('YOLO','M-14 0L-5 10L15 -11','#ceafff')]):
        x=110+200*(i%2)
        y=82+102*(i//2)
        b+=f'<g transform="translate({x} {y})"><path d="M0 -31L27 -16V16L0 31L-27 16V-16Z" fill="{col}" fill-opacity=".1" stroke="{col}" stroke-width="2"/><path d="{icon}" fill="none" stroke="{col}" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/><circle class="glow" cx="24" cy="-15" r="4" fill="{col}"/></g>'+t(x,y+51,name,13,white,600,'middle')
    save('badges',420,264,'GitHub achievements verified December 2026',b)

if __name__=='__main__':
    days=calendar()
    print("Public calendar days:",len(days))
    stats(days)
    draw(days,fetch_public_repos())
