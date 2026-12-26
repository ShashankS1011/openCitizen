// Inline, offline pedestrian map. Use the export's node numbers, including
// floor level, throughout. Project onto the plan only when drawing.
function walkGraph(payload){
 function rows(encoded,columns,divisor=1){
  const bytes=atob(encoded),last=new Array(columns).fill(0),out=[]
  let i=0
  while(i<bytes.length){
   const row=[]
   for(let j=0;j<columns;j++){
    let bits=0,shift=0,b
    do{
     if(i>=bytes.length||shift>28)throw Error('Invalid walking data')
     b=bytes.charCodeAt(i++)
     bits|=(b&127)<<shift
     shift+=7
    }while(b&128)
    last[j]+=(bits>>>1)^-(bits&1)
    row.push(last[j]/divisor)
   }
   out.push(row)
  }
  return out
 }
 const xyz=rows(payload.points,3,1e5),adj=xyz.map(()=>[])
 for(const [a,b] of rows(payload.edges,2)){
  const p=xyz[a],q=xyz[b],w=Math.hypot(q[0]-p[0],q[1]-p[1],q[2]-p[2])
  adj[a].push([b,w]);adj[b].push([a,w])
 }
 const key=(a,b)=>Math.min(a,b)*xyz.length+Math.max(a,b)
 const steps=new Set(payload.stairs.map(([a,b])=>key(a,b)))
 const paints=new Map(payload.crossings.map(r=>[key(r[0],r[1]),r]))
 // Cache one complete distance tree while the visitor browses destinations.
 const dist=new Float64Array(xyz.length),prev=new Int32Array(xyz.length)
 let source=-1
 function start(from){
  if(source===from)return
  source=from;dist.fill(Infinity);prev.fill(-1);dist[from]=0
  const heap=[[0,from]]
  while(heap.length){
   const [cost,u]=heap[0],last=heap.pop()
   if(heap.length){
    let i=0
    while(i*2+1<heap.length){
     let child=i*2+1
     if(child+1<heap.length&&heap[child+1][0]<heap[child][0])child++
     if(heap[child][0]>=last[0])break
     heap[i]=heap[child];i=child
    }
    heap[i]=last
   }
   if(cost!==dist[u])continue
   for(const [v,len] of adj[u]){
    const next=cost+len
    if(next>=dist[v])continue
    dist[v]=next;prev[v]=u
    let i=heap.length
    while(i){
     const parent=(i-1)>>1
     if(next>=heap[parent][0])break
     heap[i]=heap[parent];i=parent
    }
    heap[i]=[next,v]
   }
  }
 }
 function route(to){
  if(!Number.isFinite(dist[to]))return null
  const nodes=[],links=[],flights=[]
  for(let v=to;v!==-1;v=prev[v])nodes.push(v)
  nodes.reverse()
  let up=0,down=0,crossings=0
  for(let i=1;i<nodes.length;i++){
   const a=nodes[i-1],b=nodes[i],id=key(a,b)
   const rise=xyz[b][2]-xyz[a][2]
   if(rise>0)up+=rise;else down-=rise
   if(steps.has(id))flights.push(i)
   const line=paints.get(id)
   if(line){
    const [forward,,first,second,count]=line
    links.push(a===forward?[first,second]:[second,first])
    crossings+=count
   }
  }
  return {nodes,links,metres:dist[to],up,down,flights,crossings}
 }
 // Reuse the actual graph for the Walks layer. Source node numbers are
 // already in street order, so small batches give cheap viewport culling.
 let lines
 function draw(color,px){
  if(!lines){
   lines=[]
   for(let first=0;first<xyz.length;first+=256){
    const line=new Path2D(),points=[]
    for(let u=first;u<Math.min(first+256,xyz.length);u++)for(const [v] of adj[u])if(u<v){
     line.moveTo(xyz[u][0],xyz[u][1]);line.lineTo(xyz[v][0],xyz[v][1])
     points.push(xyz[u],xyz[v])
    }
    if(points.length)lines.push([bounds([points]),line])
   }
  }
  for(const [rect,path] of lines)if(inFrame(rect))stroke(path,color,px)
 }
 return {xyz,dist,start,route,draw}
}

// At city scale a block can be narrower than its number. Label the actual
// districts and let each name zoom into its constituent plots.
const zoneNames={maritime_harbor:'Harbor',capitol_civic:'Capitol',east_foundry:'East Foundry',
 grand_starport:'Starport',midtown_residential:'Midtown',neon_underworld:'Neon Market',hillside_oldtown:'Old Town'}
const zone=b=>zoneNames[b.zone]||b.zone.replaceAll('_',' ').replace(/\b\w/g,s=>s.toUpperCase())
const trades={pier:'Pier trade',quay:'Quayside trade',bourse:'Exchange district',council:'Civic offices',
 freight:'Freight handling',hangar:'Hangars',tackle:'Marine supply',works:'Workshops',kiln:'Kilns',after:'Nightlife',
 spark:'Neon venues',kitchen:'Food stalls',bazaar:'Bazaar',pottery:'Pottery',lantern:'Residential lanes',terrace:'Terrace homes'}
function cityIndex(){
 const groups=[],menu=get('areas')
 let cards=[]
 const cityWide=data.areas.length===1&&data.blocks.length>20
 const names=new Set(data.blocks.map(zone))
 if(cityWide&&names.size>1){
  menu.hidden=false
  menu.replaceChildren(new Option('All neighborhoods','0'))
  for(const name of names){
   const lots=data.blocks.filter(b=>zone(b)===name),rect=bounds(lots.map(b=>b.box))
   const distance=b=>Math.hypot(...b.rect.mid.map((v,i)=>v-rect.mid[i]))
   const anchor=lots.slice().sort((a,b)=>distance(a)-distance(b))[0].rect.mid
   groups.push({name,lots,anchor,rect,cluster:true})
  }
  groups.sort((a,b)=>b.anchor[1]-a.anchor[1])
  groups.forEach((g,i)=>menu.add(new Option(g.name+' · '+g.lots.length,i+1)))
  menu.onchange=()=>{const group=groups[+menu.value-1];if(group)visit(group);else inspect(null)}
 }
 function visit(group){
  clearTip()
  menu.value=String(groups.indexOf(group)+1)
  if(!guide.active){selected=leg=null;info()}
  center=group.rect.mid.slice()
  scale=framing(group.rect,68)
  schedule()
 }
 function overview(){
  cards=[]
  if(guide.active||!groups.length||scale>=.42||scale>.22&&current())return false
  ctx.save()
  ctx.font='600 12px system-ui';ctx.textAlign='center';ctx.textBaseline='middle'
  const landscape=width>height
  for(const group of groups){
   const [x,y]=point(group.anchor)
   if(x<0||y<0||x>width||y>height)continue
   const w=ctx.measureText(group.name).width+18,h=24
   // Try offsets to each side of the spine. Keep controls and previous labels clear.
   let card=null
   const side=(landscape?y<height/2:x<width/2)?-1:1
   for(const gap of [48,80,112,144]){
    for(const sign of [side,-side]){
     const left=landscape?x-w/2:x+sign*(gap+w/2)-w/2,top=landscape?y+sign*gap-h/2:y-h/2
     const a=Math.max(6,Math.min(width-w-6,left)),b=Math.max(8,Math.min(height-h-56,top))
     if(b<44&&a+w>width-50||a<x+10&&a+w>x-10&&b<y+8&&b+h>y-8)continue
     if(cards.some(c=>a<c.a+c.w+5&&a+w+5>c.a&&b<c.b+h+5&&b+h+5>c.b))continue
     card={a,b,w,h,group};break
    }
    if(card)break
   }
   if(!card)continue
   cards.push(card)
   const {a,b}=card
   ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(a+w/2,b+h/2)
   ctx.lineWidth=3;ctx.strokeStyle='#102129';ctx.stroke()
   ctx.lineWidth=1;ctx.strokeStyle='#9ae9d2';ctx.stroke()
   ctx.beginPath();ctx.arc(x,y,2.7,0,7);ctx.fillStyle='#a1f3dd';ctx.fill()
   ctx.beginPath();ctx.roundRect(a,b,w,h,5)
   ctx.fillStyle=hover===group?'#a8f6df':'#091a22f5';ctx.fill()
   ctx.strokeStyle=hover===group?'#bafae9':'#4e7b7c';ctx.stroke()
   ctx.fillStyle=hover===group?'#10242d':'#cdf4eb';ctx.fillText(group.name,a+w/2,b+h/2+.2)
  }
  ctx.restore()
  return true
 }
 function hit(x,y){
  return cards.find(c=>x>=c.a&&x<=c.a+c.w&&y>=c.b&&y<=c.b+c.h)?.group
 }
 function orient(){
  if(groups.length)portrait=(width>height)===(all.h>all.w)
 }
 function current(){return groups[+menu.value-1]}
 function describe(group){
  const places=group.lots.map(b=>b.places[0]).filter(Boolean)
  if(!places.length)return ''
  const tradesHere=new Map(),wealth=places.map(p=>Math.round(p.wealth*100))
  for(const p of places)tradesHere.set(p.trade,(tradesHere.get(p.trade)||0)+1)
  const activity=[...tradesHere].sort((a,b)=>b[1]-a[1]).slice(0,3).map(([key])=>trades[key]||key)
  return activity.join(' · ')+' · Block wealth '+Math.min(...wealth)+'–'+Math.max(...wealth)+'/100'
 }
 return {overview,hit,visit,orient,current,describe,reset:()=>{if(groups.length)menu.value='0'}}
}

function visitorMap(payload){
 const api={active:false}
 if(!payload?.stops.length)return api
 let graph,stops,byLot,pad,origin,destination,itinerary,before
 const marker={ramp:'#92e5ff',counter:'#fff5ce',square:'#ffac76',upper:'#c6b4ff',gate:'#a6c9dc',
  pad:'#82ffdf',lobby:'#69f1d7',room:'#e8a6cc',lookout:'#f2bfff'}
 const groups={pad:'Landing pad',counter:'Counters',square:'Places & seating',upper:'Upstairs',
  lookout:'Gallery terraces',lobby:'Tower entrances',room:'Rooms & passages',gate:'Street connections',ramp:'Landing ramps'}
 const metres=n=>fmt(Math.round(n*10)/10)+' m'
 const lotName=b=>b.bid+' · '+(b.annex?b.name:zone(b))
 const caption=s=>s===pad?'Crown Quay landing pad':s.kind==='ramp'?s.name+' landing ramp':s.name+' · '+s.bid
 const rampKey=s=>s.name.toLowerCase().replaceAll(' ','-')
 const ramps=new Map()
 function init(){
  if(stops)return
  graph??=walkGraph(payload)
  stops=new Map();byLot=new Map()
  for(const [id,bid,name,kind,slot] of payload.stops){
   const block=find(bid),p={id,bid,kind,name,block,xy:graph.xyz[id],place:block?.places[slot]}
   if(kind==='pad')pad=p
   else if(!block)throw Error('Missing atlas address '+bid)
   if(kind==='ramp')ramps.set(rampKey(p),p)
   stops.set(id,p)
   if(!byLot.has(bid))byLot.set(bid,[])
   byLot.get(bid).push(p)
  }
  for(const lot of byLot.values()){
   const numbered=new Map()
   for(const p of lot){
    const key=p.kind+p.name,n=(numbered.get(key)||0)+1
    numbered.set(key,n)
    if(n>1)p.name=p.name.includes(' · ')?p.name.replace(' · ',' '+n+' · '):p.name+' '+n
   }
  }
  for(const end of ['from','to']){
   const lot=get(end+'Block'),stop=get(end+'Stop')
   if(pad)lot.add(new Option('Crown Quay',0))
   if(ramps.size){
    get('rampKey').hidden=false
    const group=document.createElement('optgroup');group.label='Skyport arrival';lot.append(group)
    for(const [key,stop] of ramps)group.append(new Option(stop.name,key))
   }
   const areas=new Map()
   for(const b of data.blocks.slice().sort((a,b)=>a.bid-b.bid)){
    if(!byLot.has(b.bid))continue
    if(!areas.has(zone(b))){
     const group=document.createElement('optgroup');group.label=zone(b);lot.append(group);areas.set(zone(b),group)
    }
    areas.get(zone(b)).append(new Option(lotName(b),b.bid))
   }
   lot.onchange=()=>choose(end,ramps.get(lot.value)||nearest(byLot.get(+lot.value)))
   stop.onchange=()=>choose(end,stops.get(+stop.value))
  }
 }
 function nearest(list){
  // Prefer a reachable counter. If a block is disconnected keep the user's
  // selection visible and explain the gap instead of inventing a route.
  const valid=list.filter(p=>Number.isFinite(graph.dist[p.id]))
  const options=valid.length?valid:list
  for(const kind of Object.keys(groups)){
   const matches=options.filter(p=>p.kind===kind)
   if(matches.length)return matches.sort((a,b)=>graph.dist[a.id]-graph.dist[b.id]||a.id-b.id)[0]
  }
 }
 function nearby(destination){
  // The old street grid can separate lots. Always search back from the
  // requested stop, so a suggested entrance has a real signed walk to it.
  graph.start(destination.id)
  const list=byLot.get(destination===pad?payload.quay:destination.bid)||[]
  const viable=p=>p!==destination&&Number.isFinite(graph.dist[p.id])
  const local=list.filter(viable),entrances=local.filter(p=>p.kind==='gate'||p.kind==='lobby')
  const closest=options=>options.sort((a,b)=>graph.dist[a.id]-graph.dist[b.id]||a.id-b.id)[0]
  return closest(entrances)||closest(local)||closest(Array.from(stops.values()).filter(viable))
 }
 function threshold(u,v){
  if(scale<1.2)return
  let best,r=12
  for(const b of blocks)if(inFrame(b.rect))for(const [x,y,id] of b.doors){
   const d=Math.hypot(x-u,y-v)*scale
   if(id!=null&&d<r){r=d;best=id}
  }
  if(best!=null){init();return stops.get(best)}
 }
 function openDoor(stop){
  const start=nearby(stop)
  open(start?.bid||stop.bid,stop.bid,String(start?.id),String(stop.id))
 }
 function choice(end,stop){
  const select=get(end+'Stop')
  get(end+'Block').value=stop.kind==='ramp'?rampKey(stop):stop.bid
  select.replaceChildren()
  for(const [kind,title] of Object.entries(groups)){
   const rows=byLot.get(stop.bid).filter(p=>p.kind===kind)
   if(!rows.length)continue
   const group=document.createElement('optgroup');group.label=title
   for(const p of rows)group.append(new Option(p===pad?'Landing pad':p.kind==='ramp'?'Foot of landing ramp':p.name+(p.kind==='upper'?' ↑':''),p.id))
   select.append(group)
  }
  select.value=stop.id;select.title=caption(stop);select.disabled=select.options.length===1
 }
 function choose(end,p){
  if(end==='from')origin=p
  else destination=p
  refresh()
 }
 function open(from,to,start,stop){
  // Optional node IDs are local to this signed export. Validate the owning
  // block too, so stale links cannot silently pick a stop in another ward.
  init()
  const district=zones.current()
  before={mode,area,selected,leg,center:center.slice(),scale,width,height,portrait,menu:get('areas').value}
  zones.reset()
  document.body.classList.add('planning')
  get('visitor').hidden=get('walkDetails').hidden=false
  get('routeOpen').setAttribute('aria-expanded','true')
  // The mobile planner changes the canvas height without a window resize.
  // Rescale its backing store and hit-test coordinates before fitting.
  resize();api.active=true
  mode=0;selected=null;leg=null
  const lot=id=>ramps.has(id)?[ramps.get(id)]:byLot.get(id==='pad'?0:+id)
  const first=lot(from)
  origin=first?.find(p=>String(p.id)===start)||first?.find(p=>p.kind==='lobby')||first?.find(p=>p.kind==='gate')||first?.[0]||pad||stops.values().next().value
  graph.start(origin.id)
  const target=to==null||to===''?district?.lots.flatMap(b=>byLot.get(b.bid)||[]):lot(to)
  const options=target||Array.from(stops.values()).filter(p=>p!==origin&&p.kind!=='pad')
  destination=target?.find(p=>String(p.id)===stop)||nearest(options.filter(p=>p!==origin))||origin
  // A lower shop may be a lot's only stop, reached from a neighboring
  // pavement. For "Walk here" start at a genuinely reachable stop.
  if(first===target&&first?.length===1&&start==null&&stop==null)
   origin=nearby(destination)||origin
  refresh()
 }
 function close(restore=true){
  api.active=false;document.body.classList.remove('planning')
  get('visitor').hidden=get('walkDetails').hidden=true
  get('routeOpen').setAttribute('aria-expanded','false');resize()
  mode=before.mode;portrait=width<height
  if(restore){
   setArea(before.area);selected=before.selected;leg=before.leg
   get('areas').value=before.menu
   clearTip();position()
   if(before.width===width&&before.height===height){
    portrait=before.portrait;fit=framing(all,portrait?54:94);center=before.center;scale=before.scale
   }
   info();schedule()
   get('routeOpen').focus({preventScroll:true})
  }
 }
 function padding(){return width<500?86:116}
 function focus(box){
  clearTip();center=box.mid.slice();scale=Math.min(21,framing(box,padding()));schedule()
 }
 function fitRoute(){
  if(!itinerary){if(destination.block)viewLot(destination.block);else focus(bounds([[destination.xy]]));return}
  const box=bounds([itinerary.nodes.map(i=>graph.xyz[i])])
  // Fit thin journeys along the long screen axis without rotating short
  // local walks. The compass follows the same transform as the plan.
  portrait=width<height
  const inset=padding(),initial=framing(box,inset)
  portrait=!portrait
  if(framing(box,inset)<=initial*1.1||Math.max(box.w,box.h)<140)portrait=!portrait
  fit=framing(all,portrait?54:94)
  focus(box)
  // Shift spare space towards the surrounding city.
  if(Math.max(box.w,box.h)>120){
   const size=portrait?[height,width]:[width,height]
   for(let i=0;i<2;i++){
    const room=Math.max(0,((size[i]-inset)/scale-(i?box.h:box.w))*.37)
    center[i]+=Math.max(-room,Math.min(room,all.mid[i]-center[i]))
   }
  }
 }
 function viewLot(b){
  if(b.area!==area)setArea(b.area)
  focus(b.rect)
 }
 function refresh(){
  graph.start(origin.id)
  itinerary=graph.route(destination.id)
  const b=destination.block,profile=destination.place
  const current=b?.area||find(payload.quay)?.area||area
  zones.reset()
  if(current!==area)setArea(current)
  const homes=[...blocks.map(b=>b.box)]
  if(pad&&area.dock)homes.push(...area.dock.decks,[pad.xy])
  all=bounds(homes);fit=framing(all,portrait?54:94)
  choice('from',origin);choice('to',destination)
  get('walkLength').textContent=itinerary?metres(itinerary.metres):'No walking route'
  const details=get('walkGrade'),ribbon=get('legs')
  get('startHere').hidden=!!itinerary
  ribbon.replaceChildren()
  if(itinerary){
   const route=itinerary,count=route.crossings
   details.textContent=route.nodes.length===1?'Already there':
    '↑ '+metres(route.up)+'   ↓ '+metres(route.down)+(route.flights.length?' · Stairs':'')+
    (count?' · '+count+' marked crossing'+(count===1?'':'s'):'')
   const lots=[]
   for(const [a,b] of route.links)for(const id of [a,b])if(lots.at(-1)!==id)lots.push(id)
   for(const id of lots)button('legs',String(id),()=>viewLot(find(id)))
  }else{
   details.textContent='No continuous surveyed path between these stops.'
   get('startHere').onclick=()=>{
    const start=nearby(destination)
    if(start)choose('from',start)
    else{graph.start(origin.id);get('startHere').hidden=true}
   }
  }
  get('showWalk').hidden=!itinerary
  get('fromPad').hidden=!pad||origin===pad||destination===pad
  get('walkStop').textContent=caption(destination)
  const use=profile
  let description=b?zone(b)+' · '+b.name:'Crown Quay · disembarkation deck'
  if(destination.kind==='ramp')description='Passenger terminal · surveyed foot of ramp'
  if(use){
   description+=' · '+(trades[use.trade]||use.trade.replaceAll('_',' '))+' · Wealth '+Math.round(100*use.wealth)+'/100'
  }
  get('walkPlace').textContent=description
  fitRoute()
 }
 get('routeOpen').hidden=false
 get('routeOpen').onclick=()=>open(leg?.a??(selected?.annex?selected.bid:null),selected?.bid||leg?.b)
 get('stopPlan').onclick=()=>close()
 get('swap').onclick=()=>{[origin,destination]=[destination,origin];refresh()}
 get('fromPad').onclick=()=>choose('from',pad)
 get('showWalk').onclick=fitRoute
 get('showStop').onclick=()=>focus(bounds([[destination.xy]]))
 function ink(){
  if(api.active&&scale<1.05)return
  graph??=walkGraph(payload)
  graph.draw(api.active?'#a3e9e33f':scale<.52?'#ffd58982':colors.walks,
   api.active?1.3:Math.min(3,Math.max(1,scale*.42)))
 }
 function visible(p){
  return (p.block||find(payload.quay))?.area===area
 }
 function pick(u,v){
  let best=null,radius=13
  if(scale>=1.4)for(const p of stops.values()){
   if(!visible(p)||p.kind==='gate'&&scale<3)continue
   const d=Math.hypot(p.xy[0]-u,p.xy[1]-v)*scale
   if(d<radius){radius=d;best=p}
  }
  if(best)return best
  return blocks.find(b=>byLot.has(b.bid)&&ctx.isPointInPath(b.shapes.plot,u,v,'evenodd'))
 }
 function pin(p,letter,color,offset){
  const [x,y]=point(p.xy)
  ctx.lineWidth=2;ctx.strokeStyle='#091818';ctx.beginPath()
  ctx.moveTo(x,y);ctx.lineTo(x+offset,y-18);ctx.stroke()
  ctx.beginPath();ctx.arc(x+offset,y-18,11,0,7)
  ctx.fillStyle=color;ctx.fill();ctx.stroke()
  ctx.font='bold 13px system-ui';ctx.textAlign='center';ctx.textBaseline='middle'
  ctx.fillStyle='#0c2026';ctx.fillText(letter,x+offset,y-17.5)
 }
 function coast(dock){
  if(!dock.shore.length)return
  const line=new Path2D()
  for(const [x,y] of dock.shore)line.lineTo(x,y)
  const water=new Path2D(line)
  water.lineTo(-5000,dock.shore.at(-1)[1]);water.lineTo(-5000,dock.shore[0][1])
  paint(water,'#112933')
  ctx.save()
  for(const shift of [-10,-15]){
   ctx.save();ctx.translate(shift,0);stroke(line,'#1d414d',.8);ctx.restore()
  }
  stroke(line,'#55757c',Math.max(1,2.4*scale))
  for(const face of dock.decks){
   const plate=new Path2D()
   for(const [x,y] of face)plate.lineTo(x,y)
   plate.closePath();paint(plate,'#415e66','#73969b',1)
  }
  for(const r of [.25,.43]){
   const arc=new Path2D()
   arc.arc(...dock.centre,r*dock.size,0,Math.PI*2)
   stroke(arc,'#9ed5c9',1.3)
  }
  ctx.restore()
 }
 function compass(){
  ctx.save();ctx.translate(width-25,27)
  ctx.beginPath();ctx.arc(0,0,17,0,7);ctx.fillStyle='#0b151ce8';ctx.fill()
  ctx.rotate(portrait?Math.PI/2:0)
  ctx.beginPath();ctx.moveTo(0,-12);ctx.lineTo(5,0);ctx.lineTo(0,-3);ctx.lineTo(-5,0)
  ctx.fillStyle='#9ae9d2';ctx.fill();ctx.translate(0,6);ctx.rotate(portrait?-Math.PI/2:0)
  ctx.font='650 10px system-ui';ctx.textAlign='center';ctx.textBaseline='middle'
  ctx.fillText('N',0,0);ctx.restore()
 }
 function drawRoute(){
  ctx.save()
  if(scale>=1.4){
   for(const p of stops.values()){
    if(!visible(p)||p.kind==='gate'&&scale<3)continue
    const [x,y]=point(p.xy)
    if(x<0||x>width||y<0||y>height)continue
    ctx.beginPath();ctx.arc(x,y,p===hover?6:Math.min(4.8,2+scale*.32),0,7)
    ctx.fillStyle=marker[p.kind];ctx.fill()
    ctx.strokeStyle='#10232a';ctx.lineWidth=1.5;ctx.stroke()
   }
  }
  const pts=itinerary?.nodes.map(i=>point(graph.xyz[i]))||[]
  if(pts.length){
   ctx.lineJoin=ctx.lineCap='round'
   ctx.beginPath();for(const [x,y] of pts)ctx.lineTo(x,y)
   ctx.lineWidth=8;ctx.strokeStyle='#0c161be8';ctx.stroke()
   ctx.lineWidth=3.8;ctx.strokeStyle='#ffd077';ctx.stroke()
   if(itinerary.flights.length){
    ctx.beginPath()
    for(const i of itinerary.flights){ctx.moveTo(...pts[i-1]);ctx.lineTo(...pts[i])}
    ctx.strokeStyle=marker.upper;ctx.lineWidth=4.5;ctx.stroke()
   }
   let ahead=54
   for(let i=1;i<pts.length;i++){
    const [x,y]=pts[i-1],dx=pts[i][0]-x,dy=pts[i][1]-y,length=Math.hypot(dx,dy)
    while(ahead<length){
     const cx=x+dx*ahead/length,cy=y+dy*ahead/length
     if(cx>=0&&cy>=0&&cx<=width&&cy<=height){
      ctx.save();ctx.translate(cx,cy);ctx.rotate(Math.atan2(dy,dx))
      ctx.beginPath();ctx.moveTo(-3,-4);ctx.lineTo(2,0);ctx.lineTo(-3,4)
      ctx.strokeStyle='#10232a';ctx.lineWidth=4.2;ctx.stroke()
      ctx.strokeStyle='#fff5d6';ctx.lineWidth=2.2;ctx.stroke();ctx.restore()
     }
     ahead+=86
    }
    ahead-=length
   }
  }
  if(itinerary&&origin!==destination){
   const a=point(origin.xy),b=point(destination.xy)
   const offset=Math.hypot(a[0]-b[0],a[1]-b[1])<28?14:0
   pin(origin,'A','#90f3d9',-offset);pin(destination,'B','#ffd077',offset)
  }else pin(destination,'B','#ffd077',0)
  compass()
  ctx.restore()
 }
 return Object.assign(api,{open,close,pick,threshold,openDoor,coast,ink,draw:drawRoute,resize:fitRoute,caption,
  select:item=>choose('to',item.xy?item:nearest(byLot.get(item.bid)))})
}
