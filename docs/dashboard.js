'use strict'
const $ = id => document.getElementById(id)
const icons = {
  settings:'M4 7h7m4 0h5M4 17h3m4 0h9M15 7a2 2 0 1 1-4 0 2 2 0 1 1 4 0M11 17a2 2 0 1 1-4 0 2 2 0 1 1 4 0',
  reset:'M3 11a9 9 0 1 1 2 7M3 4v7h7',pause:'M8 5v14M16 5v14',play:'M6 4v16l13-8z',
  Scout:'M4 8V4h4m8 0h4v4m0 8v4h-4m-8 0H4v-4M2 12h20',
  Analyst:'M5 19v-6m7 6V5m7 14V9',
  Executor:'M14 2 4 14h7l-1 8 10-13h-7z'
}
const icon = key => '<svg viewBox="0 0 24 24"><path d="'+icons[key]+'"/></svg>'
const fmt = n => n.toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2})
const money = n => (n<0?'−':'')+'$'+fmt(Math.abs(n))
const signed = n => (n>0?'+':'')+money(n)
const time = t => new Date(t).toISOString().slice(11,19)
const green='#b9f565', purple='#ab97ff'
let data=[], paused=false, live=false, historyMode=false, range=5, size=.01, threshold=5
let total, trades, balance, seed, mid, phase, timer, generation=0, message='', visible=[]
$('settings').innerHTML=icon('settings')
$('reset').innerHTML=icon('reset')+'Reset'
$('cards').innerHTML=['Paper balance','Realized P&L','Executed trades','Price spread'].map((label,i)=>
  '<section class="metric"><span class="sub">'+label+'</span><strong id="v'+i+'"></strong><small id="s'+i+'"></small><canvas id="c'+i+'"></canvas></section>').join('')

function random(){
  seed=(Math.imul(1664525,seed)+1013904223)>>>0
  return seed/4294967296
}
function simulate(){
  mid+=(random()-.47)*340+(67500-mid)*.035
  phase+=.18
  const delta=310*Math.sin(phase)+120*(random()-.5)+(random()<.085?1380:0)
  return [mid-delta/2,mid+delta/2].map(price=>({
    ask:price+3,bid:price-3,volume:Math.floor(random()*1100)
  }))
}
async function fetchQuotes(){
  const get=async url=>{
    const response=await fetch(url,{cache:'no-store',signal:AbortSignal.timeout(6000)})
    if(!response.ok) throw Error('Exchange unavailable')
    return response.json()
  }
  const [a,b]=await Promise.all([
    get('https://api.binance.com/api/v3/ticker/24hr?symbol=BTCUSDT'),
    get('https://api.exchange.coinbase.com/products/BTC-USDT/ticker')
  ])
  return [{ask:+a.askPrice,bid:+a.bidPrice,volume:+a.volume},{ask:+b.ask,bid:+b.bid,volume:+b.volume}]
}
function record(quotes,t){
  const [a,b]=quotes
  Object.assign(a,{name:'Binance',fee:.001})
  Object.assign(b,{name:'Coinbase',fee:.005})
  const row=evaluateScan(quotes,size,threshold,balance)
  if(!row.reason) trades++
  total++
  balance=row.balance
  data.push({...row,t,trades,a:(a.ask+a.bid)/2,b:(b.ask+b.bid)/2})
  if(data.length>1201)data.shift()
}
async function cycle(id){
  if(id!==generation || paused)return
  try{
    const quotes=live?await fetchQuotes():simulate()
    if(id!==generation)return
    record(quotes,Date.now())
    message=''
  }catch{
    if(id!==generation)return
    message='Quotes unavailable · Retrying'
  }
  render()
  timer=setTimeout(()=>cycle(id),3000)
}
function start(){
  clearTimeout(timer)
  generation++
  data=[];total=trades=0;balance=10000;seed=57;mid=67500;phase=0;paused=false
  message=live?'Connecting…':''
  $('filter').selectedIndex=0
  if(!live){
    const now=Date.now()
    for(let i=100;i>0;i--)record(simulate(),now-i*3000)
  }
  render()
  cycle(generation)
}
function plot(canvas,series,colors,full=false){
  const w=canvas.clientWidth,h=canvas.clientHeight,dpr=window.devicePixelRatio||1
  if(!w||!h)return
  canvas.width=w*dpr;canvas.height=h*dpr
  const c=canvas.getContext('2d')
  c.scale(dpr,dpr)
  const values=series.flat()
  if(!values.length){c.fillStyle='#999';c.fillText('Waiting for exchange data',10,h/2);return}
  const max=Math.max(...values),min=Math.min(...values),span=max-min||1
  const width=w-(full?68:2),height=h-(full?42:6),pad=full?11:3
  const x=i=>1+i*width/Math.max(1,series[0].length-1)
  const y=v=>pad+height*(1-(v-min)/span)
  if(full){
    c.font='11px system-ui';c.fillStyle='#929aa5';c.textBaseline='middle'
    for(let i=0;i<=4;i++){
      let v=min+span*i/4
      c.strokeStyle='#292e32';c.setLineDash([4,5]);c.beginPath();c.moveTo(0,y(v));c.lineTo(width,y(v));c.stroke()
      c.fillText(v.toLocaleString('en-US',{maximumFractionDigits:span<10?2:0}),width+10,y(v))
    }
    c.setLineDash([])
    const ticks=Math.min(visible.length-1,w<460?3:5)
    for(let i=0;i<=ticks;i++){
      const j=Math.round(i*(visible.length-1)/(ticks||1))
      c.textAlign=i===0?'left':i===ticks?'right':'center'
      c.fillText(time(visible[j].t),x(j),h-10)
    }
  }
  series.forEach((points,k)=>{
    const color=colors[k],last=points.length-1
    c.beginPath();points.forEach((v,i)=>c.lineTo(x(i),y(v)))
    c.strokeStyle=color;c.lineWidth=full?2:1.4;c.lineJoin='round';c.stroke()
    c.lineTo(x(last),height+pad);c.lineTo(0,height+pad)
    const fill=c.createLinearGradient(0,0,0,height+pad)
    fill.addColorStop(0,color+'30');fill.addColorStop(1,color+'00')
    c.fillStyle=fill;c.fill()
    if(full){c.fillStyle=color;c.beginPath();c.arc(x(last),y(points[last]),3,0,7);c.fill()}
  })
}
function draw(){
  if(historyMode)return
  visible=data.filter(r=>r.t>=data.at(-1).t-range*60000)
  plot($('chart'),[visible.map(r=>r.a),visible.map(r=>r.b)],[green,purple],true)
  const series=data.slice(-32)
  ;['balance','net','trades','gap'].forEach((key,i)=>plot($('c'+i),[series.map(r=>r[key])],[i===3?purple:green]))
}
function render(){
  const r=data.at(-1)
  $('state').textContent=paused?'Paused':message|| (live?'Live quotes':'Simulated feed')
  $('pause').innerHTML=paused?icon('play')+'Resume':icon('pause')+'Pause'
  $('subtitle').textContent=(live?'Public exchange quotes':'Synthetic prices')+' · '+size+' BTC per trade · '+money(threshold)+' net threshold'
  $('bn').textContent=r?money(r.a):'—'
  $('cb').textContent=r?money(r.b):'—'
  const pnl=balance-10000
  const metrics=[[money(balance),'Started at $10,000'],[signed(pnl),(pnl/100).toFixed(2)+'% return'],[trades,total+' scans'],[r?money(r.gap):'—','Per BTC']]
  metrics.forEach(([value,label],i)=>{
    $('v'+i).textContent=value;$('s'+i).textContent=label
  })
  $('v1').className='green'
  $('agents').innerHTML=[
    ['Scout','Matched','Compared both exchange quotes',green],
    ['Analyst',r?signed(r.net):'—',r?money(r.costs)+' in fees and slippage':'',purple],
    ['Executor',r?.reason?'Skipped':'Executed',r?.reason||'Paper trade recorded','#7ec9ff']
  ].map(([name,status,detail,color])=>'<div class="agent"><span class="badge" style="color:'+color+';background:'+color+'12">'+icon(name)+'</span><div><div class="row"><b>'+name+'</b><span class="chip '+(!message&&status==='Executed'?'green':'')+'">'+(message?'Waiting':status)+'</span></div><p>'+(message?'Waiting for valid quotes':detail)+'</p></div></div>').join('')
  $('last').textContent=r?time(r.t)+' UTC':'—'
  $('tip').hidden=true
  logRows();draw()
}
function logRows(){
  const filter=historyMode?$('filter').value:'All scans'
  const rows=data.filter(r=>filter==='All scans'||filter===(r.reason?'Skipped':'Executed')).slice(historyMode?0:-6).reverse()
  $('log').innerHTML=rows.map(r=>'<tr><td>'+time(r.t)+'</td><td>'+r.buy+' → '+r.sell+'</td><td>'+money(r.gap)+'</td><td>'+money(r.costs)+'</td><td class="'+(r.net>=0?'green':'red')+'">'+signed(r.net)+'</td><td><span class="chip '+(r.reason?'':'green')+'">'+(r.reason||'Executed')+'</span></td></tr>').join('')||'<tr><td colspan="6">No matching scans yet</td></tr>'
}
function view(history){
  historyMode=history
  $('historyTab').classList.toggle('on',history)
  $('home').classList.toggle('on',!history)
  $('title').textContent=history?'Trade history':'Market overview'
  $('logTitle').textContent=history?'Latest 1,201 scans':'Recent activity'
  $('overview').hidden=$('all').hidden=history
  $('filter').hidden=!history
  render();window.scrollTo(0,0)
}
$('historyTab').onclick=$('all').onclick=()=>view(true)
$('home').onclick=()=>view(false)
$('filter').onchange=logRows
$('ranges').onclick=e=>{
  if(e.target.tagName!=='BUTTON')return
  $('ranges').querySelector('.on').classList.remove('on')
  e.target.classList.add('on')
  range=parseInt(e.target.textContent)*(e.target.textContent.endsWith('h')?60:1)
  draw()
}
$('chart').onpointermove=e=>{
  if(!visible.length)return
  const width=$('chart').clientWidth,tip=$('tip')
  const r=visible[Math.round(Math.min(1,Math.max(0,e.offsetX/(width-68)))*(visible.length-1))]
  tip.hidden=false
  tip.innerHTML=time(r.t)+' UTC<br>Binance '+money(r.a)+'<br>Coinbase '+money(r.b)
  tip.style.left=Math.min(e.offsetX+8,width-tip.offsetWidth)+'px'
}
$('chart').onpointerleave=()=>$('tip').hidden=true
$('pause').onclick=()=>{
  paused=!paused;clearTimeout(timer);generation++
  render();if(!paused)cycle(generation)
}
$('settings').onclick=()=>{
  $('feed').value=live?'live':'demo';$('size').value=size;$('threshold').value=threshold
  $('prefs').showModal()
}
$('cancel').onclick=()=>$('prefs').close()
$('form').onsubmit=e=>{
  e.preventDefault()
  live=$('feed').value==='live';size=+$('size').value;threshold=+$('threshold').value
  $('prefs').close();start()
}
$('reset').onclick=()=>$('confirmReset').showModal()
$('back').onclick=()=>$('confirmReset').close()
$('restart').onclick=()=>{$('confirmReset').close();start()}
window.addEventListener('resize',draw)
start()
