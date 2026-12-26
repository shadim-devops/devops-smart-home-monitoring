const $ = selector => document.querySelector(selector);
const icons = [
  '<rect x="2" y="6" width="13" height="12" rx="3"/><path d="m15 10 7-4v12l-7-4"/><circle cx="6" cy="10" r=".6"/>',
  '<rect x="2" y="2" width="20" height="20" rx="5"/><circle cx="12" cy="12" r="7"/><path d="M9 11v2m6-2v2"/>',
  '<path fill="currentColor" stroke="none" d="M4 16C-1 10 7 8 5 3c3 1 4 4 4 6 3-3 0-5 4-9-1 5 5 6 3 10 2-1 3-3 3-5 4 5 4 9 1 11ZM5 18h14l-2 2H7Zm3 3h8q-4 5-8 0"/>',
  '<path d="M21 13a9 9 0 1 0-9 9 7 7 0 1 0-7-7 5 5 0 1 0 5-5 3 3 0 1 0 3 3M5 6 4 3l4 1m4 0 2-3 2 4m3 3 3-1-1 5"/>'
];
const colors = ['#70abff','#b598ff','#ff765d','#ffae48'];
const yes = v => v == null ? '—' : v ? 'Yes' : 'No';
const clock = date => date.toLocaleTimeString('en-GB');
const escapeText = s => String(s).replaceAll('&','&amp;').replaceAll('<','&lt;');
const status = on => on==null?"API unavailable":'<span class="status '+(on?'':'off')+'">'+(on?'Online':'Offline')+'</span>';
let selected = 0, items = [];

function build({devices={}, series={}, prometheus=false, grafana={}}) {
  const last = key => series[key]?.at(-1);
  const result = ['cam_1','cam_2'].map((id,i) => {
    const d = devices[id] || {};
    const state = last('smart_home_camera_online'+id);
    const metric = 'smart_home_motion_detected'+id;
    const api = typeof d.online === 'boolean';
    const demo = !api && state == null && last(metric) == null;
    const value = demo ? false : d.motion_detected ?? last(metric);
    return {
      name:'Camera '+(i+1), type:0, id, enabled:api ? d.online : null,
      source:demo?'Demo Mode':api?'FastAPI':'Prometheus',
      online:api?d.online:demo?i===0:state,
      brief:value==null?'No data':value?'Motion detected':'No motion',
      rows:{
        'Motion':yes(value), 'Privacy mode':yes(demo ? i===1 : d.privacy_mode),
        'Last seen':d.last_seen ? clock(new Date(d.last_seen)) : demo ? (i?'12 min ago':clock(new Date())) : '—'
      },
      label:'Motion', history:demo ? Array.from({length:61},(_,n)=>+(i===0 && n%23<3)) : series[metric]
    };
  });

  for (const [i,id] of ['plug_1','plug_2'].entries()) {
    const d = devices[id] || {};
    const online = typeof d.online === 'boolean' ? d.online : null;
    const power = d.power_on === true ? 'ON' : d.power_on === false ? 'OFF' : '—';
    const watts = Number.isFinite(d.power_watts) ? d.power_watts+' W' : '—';
    result.push({
      name:'Socket '+(i+1), type:1, online, id, enabled:d.power_on,
      source:devices[id] ? 'FastAPI' : 'FastAPI unavailable',
      brief:'Power '+power+' · '+watts,
      rows:{'Power':power, 'Power draw':watts, 'Schedule':yes(d.schedule_enabled)},
      label:'Power draw (W)', history:series['smart_home_plug_power_watts'+id]
    });
  }
  const up = last('up');
  result.push({name:'Prometheus', type:2, source:prometheus?'Prometheus':'Demo Mode', online:true,
    brief:prometheus && up==null?'No API target':'Target API · '+(up===0?'Down':'Up'),
    rows:{'Target':'smart-home-api','API reachable':yes(prometheus?up:true),'Active devices':prometheus?last('smart_home_online_devices')??'—':2},
    label:'Active devices',history:series.smart_home_online_devices});
  const real = typeof grafana.database==='string';
  result.push({name:'Grafana',type:3,source:real?'Grafana':'Demo Mode',online:!real||grafana.database==='ok',
    brief:real?'Database · '+grafana.database:'Database · ok',
    rows:{'Database':real?grafana.database:'ok','Version':real?grafana.version??'—':'11.2.0','Health check':'/api/health'}});
  return result;
}

function chart(item) {
  const values = item.history;
  if (!values?.some(Number.isFinite)) return '';
  const max = Math.max(0,...values);
  const line = values.map((v,i)=>v==null?'':(values[i-1]==null?'M':'H')+i*5+(values[i-1]==null?' ':'V')+(60-55*v/(max||1))).join('');
  return `<footer>${item.label} · 15 min · ${item.source==='Demo Mode'?'Demo Mode':'Prometheus'}
    <svg class="chart" viewBox="0 0 300 65" preserveAspectRatio="none"><path stroke="#28354b" d="M0 5H300M0 32H300M0 60H300"/><path d="${line}"/></svg>
    <div class="row"><small>−15 min</small><small>Max ${max}</small><small>Now</small></div></footer>`;
}

function render() {
  const demos = items.filter(x=>x.source==='Demo Mode').length;
  const count = items.filter(x=>x.online).length;
  $('#mode').textContent = demos ? 'Demo Mode · '+demos+'/6' : items.some(x=>x.online==null) ? 'Partial data' : 'Connected';
  $('#mode').className = demos || items.some(x=>x.online==null)?'':'live';
  $('#summary').innerHTML = '6 items '+status(true)+' '+count+' '+status(false)+' '+items.filter(x=>x.online!=null && !x.online).length;
  items.forEach((x,i)=>{
    let tile = $('#tiles').children[i];
    if (!tile) {
      tile = $('#tiles').appendChild(document.createElement('div'));
      tile.appendChild(document.createElement('button')).className='details';
      if (x.id) tile.appendChild(document.createElement('button')).className='toggle';
    }
    const [button, control] = tile.children;
    tile.className='tile';
    tile.style.setProperty('--accent',colors[x.type]);
    if (control) {
      const available = typeof x.enabled === 'boolean';
      const action = x.type === 0 ? (x.enabled ? 'Go offline' : 'Go online')
                                  : (x.enabled ? 'Turn power OFF' : 'Turn power ON');
      control.disabled = !available || pending !== null;
      control.textContent = pending === x.id ? 'Updating…' : available ? action : 'Control unavailable';
      control.setAttribute('aria-label', x.name+' · '+control.textContent);
      control.setAttribute('aria-busy', pending === x.id);
      control.title = available ? x.name+' · '+action : 'Live FastAPI data required';
      control.onclick = () => toggle(x);
    }
    button.setAttribute('aria-pressed',selected===i);
    button.innerHTML = `<span class="row"><span class="icon"><svg viewBox="0 0 24 24">${icons[x.type]}</svg></span>${status(x.online)}</span>
      <b>${x.name}</b><span class="row"><small>${escapeText(x.brief)}</small>${x.source==='Demo Mode'?'<em>Demo Mode</em>':''}</span>`;
    button.onclick=()=>{
      selected=i;
      render();
      if(matchMedia('(max-width:800px)').matches) $('aside').scrollIntoView({behavior:'smooth'});
    };
  });
  const x = items[selected];
  $('aside').style.setProperty('--accent',colors[x.type]);
  $('aside').innerHTML = `<div class="title"><h2>${x.name}</h2>${status(x.online)}</div>
    <div class="hero"><svg viewBox="0 0 24 24">${icons[x.type]}</svg></div>
    <dl>${Object.entries({...x.rows,'Source':x.source}).map(([k,v])=>'<div class="row"><dt>'+k+'</dt><dd>'+escapeText(v)+'</dd></div>').join('')}</dl>${chart(x)}`;
}

let timer, snapshot = {}, pending = null, revision = 0;

async function toggle(item) {
  if (pending !== null || typeof item.enabled !== 'boolean') return;
  clearTimeout(timer);
  revision++; // Ignore any poll started before the command.
  pending = item.id;
  $('#refresh').disabled = true;
  $('#notice').textContent = '';
  render();
  try {
    const response = await fetch('/toggle/'+item.id, {
      method:'POST', headers:{'X-Dashboard':'toggle'}
    });
    if (!response.ok) throw Error();
    const result = await response.json();
    const field = item.type === 0 ? 'online' : 'power_on';
    if (result.device !== item.id || typeof result.data?.[field] !== 'boolean') throw Error();
    snapshot.devices[item.id] = result.data;
    items = build(snapshot);
    render();
  } catch {
    $('#notice').textContent = 'Could not confirm the change for '+item.name+
      '. Check the current status and FastAPI connection before trying again.';
  } finally {
    pending = null;
    await refresh();
  }
}

async function refresh() {
  if (pending !== null) return;
  const request = ++revision;
  clearTimeout(timer);
  $('#refresh').disabled=true;
  try {
    const response = await fetch('/api');
    if (!response.ok) throw Error();
    const data = await response.json();
    if (request !== revision) return;
    snapshot = data;
    items = build(snapshot);
    $('#time').textContent='Updated at '+clock(new Date());
  } catch {
    if (request !== revision) return;
    items=build({});
    $('#time').textContent='Dashboard server unavailable';
  }
  render();
  $('#refresh').disabled=false;
  timer=setTimeout(refresh, 3000);
}
$('#refresh').onclick=refresh;
refresh();
