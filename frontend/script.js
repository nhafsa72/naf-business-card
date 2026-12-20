let config=null, activeTab='home', lastSignature='', viewed=false;
const $=id=>document.getElementById(id);
const send=(type,extra={})=>window.parent.postMessage({isStreamlitMessage:true,type,...extra},'*');
function event(kind){if(!config||config.preview)return;send('streamlit:setComponentValue',{value:{id:Date.now().toString(36)+'-'+Math.random().toString(36).slice(2),event:kind},dataType:'json'});}
function text(tag,value,className=''){const e=document.createElement(tag);e.textContent=value;e.className=className;return e;}
function safeUrl(value){try{const u=new URL(value);return u.protocol==='https:'&&!u.username&&!u.password?u.href:null;}catch{return null;}}
function anchor(label,url,cls,eventKind='social'){const a=text('a',label,cls);a.href=safeUrl(url)||'https://www.instagram.com/nafbynafees/';a.target='_blank';a.rel='noopener noreferrer';a.addEventListener('click',()=>event(eventKind));return a;}

function desktopNavigation(){return !document.body.classList.contains('preview')&&window.innerWidth>=900;}
function closeMenu(returnFocus=false){
 const toggle=$('menu-toggle'),menu=$('site-navigation');
 toggle.setAttribute('aria-expanded','false');toggle.setAttribute('aria-label','Open navigation menu');
 if(!desktopNavigation())menu.hidden=true;
 if(returnFocus)toggle.focus();
}
function openMenu(){
 $('site-navigation').hidden=false;$('menu-toggle').setAttribute('aria-expanded','true');$('menu-toggle').setAttribute('aria-label','Close navigation menu');
 document.querySelectorAll('#site-navigation [role=tab]').forEach(b=>b.tabIndex=0);
 $('tab-'+activeTab).focus();
}
function setTab(id,focus=false){
 if(!$('tab-'+id))return;
 if(id!==activeTab){const kind={collection:'collection',info:'order_info','contact-us':'contact_page'}[id];if(kind)event(kind);}
 activeTab=id;document.querySelectorAll('main>section[role=tabpanel]').forEach(p=>p.hidden=p.id!==id);
 document.querySelectorAll('#site-navigation [role=tab]').forEach(b=>{b.setAttribute('aria-selected',String(b.dataset.tab===id));b.tabIndex=b.dataset.tab===id?0:-1});
 $('content').scrollTop=0;
 const wasOpen=$('menu-toggle').getAttribute('aria-expanded')==='true';closeMenu();
 if(focus&&desktopNavigation())$('tab-'+id).focus();
 else if(wasOpen)$('content').focus({preventScroll:true});
}
document.querySelectorAll('[data-tab]').forEach(b=>b.addEventListener('click',()=>setTab(b.dataset.tab)));
$('menu-toggle').addEventListener('click',()=>{$('menu-toggle').getAttribute('aria-expanded')==='true'?closeMenu(true):openMenu();});
$('menu-toggle').addEventListener('keydown',e=>{if(e.key==='ArrowDown'){e.preventDefault();openMenu();}});
document.addEventListener('pointerdown',e=>{if(!$('site-navigation').contains(e.target)&&!$('menu-toggle').contains(e.target))closeMenu();});
document.addEventListener('focusin',e=>{if(!$('site-navigation').contains(e.target)&&!$('menu-toggle').contains(e.target))closeMenu();});
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&$('menu-toggle').getAttribute('aria-expanded')==='true'){e.preventDefault();closeMenu(true);}});
document.querySelectorAll('#site-navigation [role=tab]').forEach(b=>b.addEventListener('keydown',e=>{
 const tabs=['home','events','collection','info','contact-us'];let i=tabs.indexOf(b.dataset.tab);
 if(['ArrowRight','ArrowLeft','ArrowDown','ArrowUp','Home','End'].includes(e.key)){
 e.preventDefault();const next=e.key==='Home'?0:e.key==='End'?tabs.length-1:(i+(['ArrowRight','ArrowDown'].includes(e.key)?1:tabs.length-1))%tabs.length;
 if(desktopNavigation())setTab(tabs[next],true);else $('tab-'+tabs[next]).focus();
 }
}));
function withFacebook(links=[]){const rows=[...links];if(!rows.some(row=>{try{return new URL(row.url).hostname.replace(/^www\./,'')==='facebook.com';}catch{return false;}}))rows.push({label:'Facebook',url:'https://www.facebook.com/profile.php?id=61597237701175',visible:true});return rows;}
const icons={etsy:'<path d="M5 21V3h14M5 12h11M5 21h14M19 3v4m0 10v4"/>',facebook:'<path d="M14 21v-8h3l.5-4H14V7c0-1.2.4-2 2-2h2V1.5A25 25 0 0 0 15 1c-3 0-5 1.8-5 5v3H7v4h3v8"/>',instagram:'<rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4"/><path d="M17.5 6.5h.01"/>',tiktok:'<path d="M14 3v12a4 4 0 1 1-4-4M14 3c0 4 3 6 6 6"/>',other:'<path d="m10 8 3-3a5 5 0 0 1 7 7l-3 3M14 16l-3 3a5 5 0 0 1-7-7l3-3M8 16l8-8"/>'};

// Convert venue-local times to UTC, including daylight saving transitions.
function eventInstant(date,time,zone){
  const [y,m,d]=date.split('-').map(Number),[h,n]=time.split(':').map(Number);
  const wall=Date.UTC(y,m-1,d,h,n);let instant=wall;
  const fmt=new Intl.DateTimeFormat('en-US',{timeZone:zone,year:'numeric',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',second:'2-digit',hourCycle:'h23'});
  for(let i=0;i<4;i++){const p=Object.fromEntries(fmt.formatToParts(new Date(instant)).map(x=>[x.type,x.value]));const represented=Date.UTC(+p.year,+p.month-1,+p.day,+p.hour,+p.minute,+p.second);const delta=wall-represented;instant+=delta;if(!delta)break;}
  return new Date(instant);
}
function calendarText(item){
  const zone=item.timezone||'America/Chicago';
  const stamp=d=>d.toISOString().replace(/[-:]/g,'').replace(/\.\d{3}Z$/,'Z');
  const esc=s=>String(s||'').replace(/\\/g,'\\\\').replace(/\r?\n/g,'\\n').replace(/;/g,'\\;').replace(/,/g,'\\,');
  const uid=encodeURIComponent(item.name+'-'+item.date+'-'+item.booth)+'@naf-business-card.streamlit.app';
  const lines=['BEGIN:VCALENDAR','VERSION:2.0','PRODID:-//NAF by Nafees//Stall Events//EN','CALSCALE:GREGORIAN','METHOD:PUBLISH','BEGIN:VEVENT','UID:'+uid,'DTSTAMP:'+stamp(new Date()),'DTSTART:'+stamp(eventInstant(item.date,item.start_time,zone)),'DTEND:'+stamp(eventInstant(item.date,item.end_time,zone)),'SUMMARY:'+esc(item.name+' — NAF by Nafees'),'LOCATION:'+esc(item.venue+', '+item.address),'DESCRIPTION:'+esc('Visit NAF by Nafees at Stall '+item.booth+'.\n'+(config?.card?.public_url||'https://naf-business-card.streamlit.app/')),'END:VEVENT','END:VCALENDAR'];
  // RFC 5545 content lines are folded at 75 UTF-8 octets.
  return lines.map(line=>{let folded='',count=0;for(const c of line){const size=new TextEncoder().encode(c).length;if(count+size>75){folded+='\r\n ';count=1;}folded+=c;count+=size;}return folded;}).join('\r\n')+'\r\n';
}
let calendarUrls=[], eventSignature='';
function eventEntries(card,now=new Date()){
  const items=card.upcoming_events??(card.upcoming_event?[card.upcoming_event]:[]);
  return items.filter(item=>item?.visible&&item.name&&item.date&&item.venue&&item.address).flatMap(item=>{
    try{
      const zone=item.timezone||'America/Chicago';
      const start=eventInstant(item.date,item.start_time,zone),end=eventInstant(item.date,item.end_time,zone);
      if(!Number.isFinite(+start)||!Number.isFinite(+end)||end<=start)return [];
      return [{item,start,end,state:now>=end?'ended':now>=start?'live':'upcoming'}];
    }catch{return [];}
  }).sort((a,b)=>(a.state==='ended')-(b.state==='ended') || (a.state==='ended'?b.end-a.end:a.start-b.start));
}
function countdownParts(start,now){
  let seconds=Math.max(0,Math.ceil((start-now)/1000));
  const days=Math.floor(seconds/86400);seconds%=86400;
  const hours=Math.floor(seconds/3600);seconds%=3600;
  const minutes=Math.floor(seconds/60);seconds%=60;
  return [days,hours,minutes,seconds];
}
function eventActionIcon(link,kind){
  const icon=document.createElement('span');icon.className='event-action-icon';icon.setAttribute('aria-hidden','true');
  const paths=kind==='directions'?'<path d="M20 10c0 6-8 11-8 11S4 16 4 10a8 8 0 1 1 16 0Z"/><circle cx="12" cy="10" r="2.5"/>':'<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M16 3v4M8 3v4M3 11h18M12 14v4m-2-2h4"/>';
  icon.innerHTML='<svg viewBox="0 0 24 24" focusable="false">'+paths+'</svg>';
  link.prepend(icon);return link;
}
function renderEventCard(entry,teaser=false,showTimer=false){
  const {item,state}=entry,zone=item.timezone||'America/Chicago';
  const box=text('aside','','event-card'+(state==='ended'?' event-ended':'')+(teaser?' event-teaser':''));
  box.dataset.eventName=item.name;
  if(teaser){box.setAttribute('aria-hidden','true');box.setAttribute('inert','');}
  else box.setAttribute('aria-label',item.name+' stall event');
  if(teaser){box.append(text('p',(state==='ended'?'Event ended · ':'Next · ')+item.name,'event-peek'));return box;}
  const top=text('div','','event-top');
  top.append(text('span',state==='ended'?'EVENT ENDED':state==='live'?'HAPPENING NOW':'MEET US IN PERSON','event-eyebrow'));
  const badges=text('div','','event-badges');
  if(showTimer){
    const timer=text('span','','event-timer-badge');timer.dataset.start=String(+entry.start);timer.dataset.end=String(+entry.end);timer.dataset.eventName=item.name;
    timer.setAttribute('role','timer');timer.setAttribute('aria-live','off');badges.append(timer);
  }
  if(item.booth)badges.append(text('span','STALL '+item.booth,'event-booth'));
  top.append(badges);
  const body=text('div','','event-body'),badge=text('div','','event-date-badge'),copy=text('div','','event-copy');
  const day=new Date(item.date+'T12:00:00Z');
  badge.append(text('span',day.toLocaleDateString('en-US',{month:'short',timeZone:'UTC'}).toUpperCase()),text('strong',day.toLocaleDateString('en-US',{day:'numeric',timeZone:'UTC'})));
  const clock=v=>{if(v==='24:00')return 'midnight';const [h,m]=v.split(':').map(Number);return (h%12||12)+(m?':'+String(m).padStart(2,'0'):'')+(h>=12?' PM':' AM')};
  const label={'America/Chicago':'CT','America/New_York':'ET','America/Denver':'MT','America/Los_Angeles':'PT','America/Phoenix':'Arizona time','Pacific/Honolulu':'Hawaii time','America/Anchorage':'Alaska time'}[zone]||zone;
  copy.append(text('h3',item.name),text('p',day.toLocaleDateString('en-US',{weekday:'long',month:'long',day:'numeric',year:'numeric',timeZone:'UTC'})+' · '+clock(item.start_time)+'–'+clock(item.end_time)+' '+label),text('p',item.venue,'event-venue'),text('p',item.address,'event-address'));
  body.append(badge,copy);box.append(top,body);
  if(state!=='ended'&&!teaser){
    const actions=text('div','','event-actions');
    actions.append(eventActionIcon(anchor('Get Directions','https://www.google.com/maps/dir/?api=1&destination='+encodeURIComponent(item.venue+', '+item.address),'','directions'),'directions'));
    const calendar=text('a','Add to Calendar');calendar.href=URL.createObjectURL(new Blob([calendarText(item)],{type:'text/calendar;charset=utf-8'}));calendarUrls.push(calendar.href);calendar.addEventListener('click',()=>event('calendar'));calendar.download=item.name.toLowerCase().replace(/[^a-z0-9]+/g,'-')+'.ics';actions.append(eventActionIcon(calendar,'calendar'));
    const details=safeUrl(item.details_url);if(details)actions.append(anchor('Event Details',details,''));
    box.append(actions);
  }
  return box;
}

function updateEvents(card,now=new Date()){
 const entries=eventEntries(card,now);
 const signature=JSON.stringify([card.upcoming_events??card.upcoming_event,entries.map(e=>[e.item.name,e.state])]);
 if(signature!==eventSignature){
  eventSignature=signature;calendarUrls.forEach(u=>URL.revokeObjectURL(u));calendarUrls=[];
  const home=$('upcoming-events'),all=$('all-events'),upcoming=entries.filter(e=>e.state!=='ended'),past=entries.filter(e=>e.state==='ended');
  home.replaceChildren();all.replaceChildren();
  document.querySelector('.events-feature').hidden=!upcoming.length;
  if(upcoming.length)home.append(renderEventCard(upcoming[0],false,true));
  for(const [label,items]of [['Upcoming events',upcoming],['Previous events',past]]){
   if(!items.length)continue;
   const group=text('div','','events-group');group.append(text('h3',label,'events-group-heading'));
   const list=text('div','','events-list');items.forEach(entry=>list.append(renderEventCard(entry,false,entry.state!=='ended')));group.append(list);all.append(group);
  }
  if(!entries.length)all.append(text('p','New event dates will be announced here. Check back soon.','empty'));
 }
 document.querySelectorAll('.event-timer-badge').forEach(timer=>{
  const start=new Date(Number(timer.dataset.start)),end=new Date(Number(timer.dataset.end)),name=timer.dataset.eventName;
  const live=now>=start&&now<end,ended=now>=end,values=countdownParts(start,now);
  timer.textContent=ended?'Event ended':live?'Live now':String(values[0]).padStart(2,'0')+'d '+values.slice(1).map(v=>String(v).padStart(2,'0')).join(':');
  timer.setAttribute('aria-label',ended?name+' has ended':live?name+' is happening now':name+' starts in '+values[0]+' days, '+values[1]+' hours, '+values[2]+' minutes, '+values[3]+' seconds');
 });
}
setInterval(()=>{if(config)updateEvents(config.card)},1000);
document.addEventListener('visibilitychange',()=>{if(!document.hidden&&config)updateEvents(config.card)});
window.addEventListener('focus',()=>{if(config)updateEvents(config.card)});

function renderContact(card){
  const socials=$('contact-socials');socials.replaceChildren();
  withEtsy(card.links).filter(row=>row.visible&&safeUrl(row.url)).forEach(row=>{
    const a=anchor('',row.url,'contact-social-button');
    const host=new URL(row.url).hostname.replace(/^www\./,'');
    const key=host==='instagram.com'?'instagram':host==='tiktok.com'?'tiktok':host==='facebook.com'?'facebook':host==='nafbynafees.etsy.com'||host==='etsy.com'?'etsy':'other';
    const icon=document.createElement('span');icon.className='contact-social-icon';icon.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true">'+icons[key]+'</svg>';
    const copy=text('span','','contact-social-copy');
    copy.append(text('strong',row.label),text('small',key==='instagram'?'Browse & message us to order':key==='tiktok'?'Watch our latest videos':key==='facebook'?'Follow our Page & updates':key==='etsy'?'Shop our jewelry & accessories':'Visit our page'));
    a.append(icon,copy);socials.append(a);
  });
  const email=String(card.email||'').trim(),valid=/^[^\s@\r\n]+@[^\s@\r\n]+\.[^\s@\r\n]+$/.test(email);
  $('email-contact').hidden=!valid;
  if(valid){$('email-address').textContent=email;$('email-button').href='mailto:'+email;$('email-button').onclick=()=>event('email');}
}

function draw(args){$('copyright-year').textContent=new Date().getFullYear();config=args;document.body.classList.toggle('preview',!!args.preview);const d=args.card;document.documentElement.style.setProperty('--ink',d.foreground);document.documentElement.style.setProperty('--accent',d.accent);document.documentElement.style.setProperty('--blush',d.background);$('name').textContent=d.name;$('tagline').textContent=d.tagline;$('description').textContent=d.description;
  const logo=$('logo');logo.replaceChildren();if(d.logo){const img=document.createElement('img');img.src=d.logo;img.alt=d.name+' logo';logo.append(img);}else{logo.innerHTML=args.flower;}
  const note=d.announcement||{};const expired=note.expires&&new Date(note.expires+'T23:59:59Z')<new Date();$('announcement').hidden=!(note.visible&&note.text&&!expired);$('announcement').textContent=note.text||'';
  updateEvents(d);
  const socials=$('header-platform-links');socials.replaceChildren();let instagram='https://www.instagram.com/nafbynafees/';headerSocialLinks(d.links).forEach(row=>{if(!safeUrl(row.url))return;const key=row.url.includes('instagram.com')?'instagram':row.url.includes('tiktok.com')?'tiktok':new URL(row.url).hostname.replace(/^www\./,'')==='facebook.com'?'facebook':'other';if(key==='instagram')instagram=row.url;const a=anchor('',row.url,'platform-link');a.setAttribute('aria-label',row.label);a.title=row.label;const span=document.createElement('span');span.className='platform-icon';span.innerHTML='<svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" aria-hidden="true">'+icons[key]+'</svg>';a.append(span,text('span',row.label,'social-label'));socials.append(a);});
  $('etsy-shop').href='https://nafbynafees.etsy.com';$('etsy-shop').onclick=()=>event('product');$('order').href=instagram;$('order').onclick=()=>event('social');$('contact').href='data:text/vcard;base64,'+args.vcard;$('contact').onclick=()=>event('contact');
  renderCollection();
  $('steps').replaceChildren(...(d.order_steps||[]).map(s=>text('li',s)));const delivery=$('delivery'),policies=$('policies');delivery.replaceChildren();policies.replaceChildren();Object.entries(d.delivery||{}).forEach(([key,value])=>{if(!value)return;const p=document.createElement('p');const names={area:'Where we deliver',pickup:'Pickup',processing:'When we ship',payment:'Payment options',returns:'Returns'};p.append(text('strong',names[key]||key),document.createTextNode(value));(key==='payment'||key==='returns'?policies:delivery).append(p);});const faqs=$('faqs');faqs.replaceChildren();(d.faqs||[]).forEach(f=>{const details=document.createElement('details');details.append(text('summary',f.question),text('div',f.answer,'detail-body'));faqs.append(details);});
  renderContact(d);
  $('qr').hidden=!args.qr;if(args.qr)$('qr').src=args.qr;$('qr-note').textContent=args.qr?'Scan to open our digital card.':'QR sharing becomes available after the published card URL is set.';$('qr-download').hidden=!args.qr;if(args.qr)$('qr-download').href=args.qr;$('qr-download').onclick=()=>event('qr');$('copy').disabled=!d.public_url;
  setTab(activeTab);syncViewport();if(!viewed&&!args.preview){viewed=true;event('view');}}
$('copy').addEventListener('click',async()=>{try{await navigator.clipboard.writeText(config.card.public_url);$('share-status').textContent='Card link copied.';event('copy');}catch{$('share-status').textContent=config.card.public_url||'Set the card URL first.';}});
window.addEventListener('message',e=>{if(e.source!==window.parent||e.data.type!=='streamlit:render')return;const signature=JSON.stringify(e.data.args);if(signature!==lastSignature){lastSignature=signature;draw(e.data.args);}else syncViewport();});send('streamlit:componentReady',{apiVersion:1});



function syncViewport(){
 const desktop=desktopNavigation(),menu=$('site-navigation'),actions=document.querySelector('.actions'),header=document.querySelector('header'),tools=document.querySelector('.header-tools');
 closeMenu();menu.hidden=!desktop;menu.setAttribute('aria-orientation',desktop?'horizontal':'vertical');
 if(desktop){header.insertBefore(menu,tools);tools.append(actions);}
 else{tools.append(menu);document.querySelector('.shell').append(actions);}
 document.querySelectorAll('#site-navigation [role=tab]').forEach(b=>b.tabIndex=b.dataset.tab===activeTab?0:-1);
 send('streamlit:setFrameHeight',{height:config?.preview?610:window.innerHeight});
}
window.addEventListener('resize',syncViewport);

function headerSocialLinks(links=[]){
 const defaults=[
 {label:'Instagram',host:'instagram.com',url:'https://www.instagram.com/nafbynafees/'},
 {label:'TikTok',host:'tiktok.com',url:'https://www.tiktok.com/@nafbynafees'},
 {label:'Facebook',host:'facebook.com',url:'https://www.facebook.com/profile.php?id=61597237701175'}
 ];
 return defaults.map(platform=>{
 const configured=links.find(row=>{try{return safeUrl(row.url)&&new URL(row.url).hostname.replace(/^www\./,'')===platform.host;}catch{return false;}});
 return {label:platform.label,url:configured?.url||platform.url};
 });
}

function withEtsy(links=[]){
 const rows=withFacebook(links).filter(row=>{try{const host=new URL(row.url).hostname;return host!=='etsy.com'&&!host.endsWith('.etsy.com');}catch{return true;}});
 rows.push({label:'Etsy shop',url:'https://nafbynafees.etsy.com',visible:true});
 return rows;
}

let activeCategory='jhumkas';
const collectionPhotos=[
  {
    "src": "collection/jhumkas/jhumka-01.jpg",
    "alt": "Red and green chandbali earrings",
    "inStock": true
  },
  {
    "src": "collection/jhumkas/jhumka-02.jpg",
    "alt": "Blush pink chandbali earrings",
    "inStock": true
  },
  {
    "src": "collection/jhumkas/jhumka-03.jpg",
    "alt": "Black and gold chandbali earrings",
    "inStock": true
  },
  {
    "src": "collection/jhumkas/jhumka-04.jpg",
    "alt": "Red and gold chandbali earrings",
    "inStock": true
  },
  {
    "src": "collection/jhumkas/jhumka-05.jpg",
    "alt": "Green and gold chandbali earrings",
    "inStock": true
  },
  {
    "src": "collection/jhumkas/jhumka-06.jpg",
    "alt": "Blue and gold chandbali earrings",
    "inStock": true
  },
  {
    "src": "collection/jhumkas/jhumka-07.jpg",
    "alt": "Bright red chandbali earrings",
    "inStock": true
  },
  {
    "src": "collection/jhumkas/jhumka-08.jpg",
    "alt": "Honey gold chandbali earrings",
    "inStock": true
  },
  {
    "src": "collection/jhumkas/jhumka-09.jpg",
    "alt": "Silver-tone chandbali earrings with white beads",
    "inStock": true
  },
  {
    "src": "collection/jhumkas/jhumka-10.jpg",
    "alt": "Gold-tone chandbali earrings with white beads",
    "inStock": true
  },
  {
    "src": "collection/jhumkas/jhumka-11.jpg",
    "alt": "Multicolor beaded jhumka earrings",
    "inStock": true
  },
  {
    "src": "collection/jhumkas/jhumka-12.jpg",
    "alt": "Red floral jhumka earrings",
    "inStock": true
  },
  {
    "src": "collection/jhumkas/jhumka-13.jpg",
    "alt": "Red classic jhumka earrings",
    "inStock": true
  },
  {
    "src": "collection/jhumkas/jhumka-14.jpg",
    "alt": "Silver-tone floral jhumka earrings with clear beads",
    "inStock": true
  },
  {
    "src": "collection/jhumkas/jhumka-15.jpg",
    "alt": "Gold-tone floral jhumka earrings with champagne beads",
    "inStock": true
  },
  {
    "src": "collection/jhumkas/jhumka-16.jpg",
    "alt": "Gold-tone jhumka earrings with blush beads",
    "inStock": true
  },
  {
    "src": "collection/jhumkas/jhumka-17.jpg",
    "alt": "Silver-tone jhumka earrings with black beads",
    "inStock": true
  },
  {
    "src": "collection/jhumkas/jhumka-18.jpg",
    "alt": "Silver-tone jhumka earrings with green beads",
    "inStock": true
  },
  {
    "src": "collection/jhumkas/jhumka-19.jpg",
    "alt": "Silver-tone jhumka earrings with clear beads",
    "inStock": true
  },
  {
    "src": "collection/jhumkas/jhumka-20.jpg",
    "alt": "Silver-tone jhumka earrings with light green beads",
    "inStock": true
  },
  {
    "src": "collection/jhumkas/jhumka-21.jpg",
    "alt": "Gold-tone jhumka earrings with red beads",
    "inStock": true
  },
  {
    "src": "collection/jhumkas/jhumka-22.jpg",
    "alt": "Silver-tone jhumka earrings with clear beads",
    "inStock": true
  },
  {
    "src": "collection/jhumkas/jhumka-23.jpg",
    "alt": "Gold-tone jhumka earrings with champagne beads",
    "inStock": true
  },
  {
    "src": "collection/jhumkas/jhumka-24.jpg",
    "alt": "Silver-tone jhumka earrings with blush pink beads",
    "inStock": true
  },
  {
    "src": "collection/jhumkas/jhumka-25.jpg",
    "alt": "Gold-tone jhumka earrings with royal blue beads",
    "inStock": true
  },
  {
    "src": "collection/jhumkas/jhumka-26.jpg",
    "alt": "Silver-tone jhumka earrings with bright red beads",
    "inStock": true
  },
  {
    "src": "collection/jhumkas/jhumka-27.jpg",
    "alt": "Gold-tone jhumka earrings with white pearl-style beads",
    "inStock": true
  },
  {
    "src": "collection/jhumkas/jhumka-28.jpg",
    "alt": "Silver-tone jhumka earrings with ruby red beads",
    "inStock": true
  },
  {
    "src": "collection/jhumkas/jhumka-29.jpg",
    "alt": "Gold-tone jhumka earrings with multicolor beads",
    "inStock": true
  }
];
function selectCategory(id,focus=false){
 if(!$('category-'+id))return;
 activeCategory=id;
 document.querySelectorAll('.collection-tabs [role=tab]').forEach(button=>{const selected=button.dataset.category===id;button.setAttribute('aria-selected',String(selected));button.tabIndex=selected?0:-1;});
 document.querySelectorAll('.collection-panel').forEach(panel=>panel.hidden=panel.id!=='collection-'+id);
 if(focus)$('category-'+id).focus();
}
document.querySelectorAll('[data-category]').forEach(button=>{
 button.addEventListener('click',()=>selectCategory(button.dataset.category));
 button.addEventListener('keydown',e=>{
  const categories=['jhumkas','chooriyan','bracelets','henna'],i=categories.indexOf(button.dataset.category);
  if(['ArrowRight','ArrowLeft','Home','End'].includes(e.key)){
   e.preventDefault();const next=e.key==='Home'?0:e.key==='End'?categories.length-1:(i+(e.key==='ArrowRight'?1:categories.length-1))%categories.length;selectCategory(categories[next],true);
  }
 });
});
const chooriyanPhotos=[
  {
    "src": "collection/chooriyan/chooriyan-01.jpg",
    "alt": "Green and gold textured chooriyan",
    "inStock": true
  },
  {
    "src": "collection/chooriyan/chooriyan-02.jpg",
    "alt": "Red and gold textured chooriyan",
    "inStock": true
  },
  {
    "src": "collection/chooriyan/chooriyan-03.jpg",
    "alt": "Multicolor chooriyan with white bead details",
    "inStock": true
  },
  {
    "src": "collection/chooriyan/chooriyan-04.jpg",
    "alt": "Multicolor chooriyan with hanging charms",
    "inStock": true
  },
  {
    "src": "collection/chooriyan/chooriyan-05.jpg",
    "alt": "Gold-tone textured chooriyan",
    "inStock": true
  },
  {
    "src": "collection/chooriyan/chooriyan-06.jpg",
    "alt": "Silver-tone patterned chooriyan with multicolor accents",
    "inStock": true
  },
  {
    "src": "collection/chooriyan/chooriyan-07.jpg",
    "alt": "Antique gold-tone embossed chooriyan",
    "inStock": true
  },
  {
    "src": "collection/chooriyan/chooriyan-08.jpg",
    "alt": "Silver-tone chooriyan with bead clusters",
    "inStock": true
  },
  {
    "src": "collection/chooriyan/chooriyan-09.jpg",
    "alt": "Antique gold-tone patterned chooriyan",
    "inStock": true
  },
  {
    "src": "collection/chooriyan/chooriyan-10.jpg",
    "alt": "Light blue chooriyan with gold accents",
    "inStock": true
  },
  {
    "src": "collection/chooriyan/chooriyan-11.jpg",
    "alt": "Blue chooriyan with gold accents",
    "inStock": true
  },
  {
    "src": "collection/chooriyan/chooriyan-12.jpg",
    "alt": "Copper-tone chooriyan with gold accents",
    "inStock": true
  },
  {
    "src": "collection/chooriyan/chooriyan-13.jpg",
    "alt": "Iridescent chooriyan with patterned outer bangles",
    "inStock": true
  }
];
function renderCollection(){
 initHomeCollection();
 renderPhotoGrid('products',collectionPhotos);
 renderPhotoGrid('chooriyan-products',chooriyanPhotos);
 selectCategory(activeCategory);
}
function renderPhotoGrid(id,photos){
 const grid=$(id);grid.replaceChildren();
 photos.forEach((photo,i)=>{
  const tile=text('a','','product collection-photo');tile.href=photo.src;tile.setAttribute('aria-label',photo.alt+' - '+stockLabel(photo)+' - open full photo');tile.addEventListener('click',e=>{e.preventDefault();event('product');openCollectionPhoto(photo,tile);});
  const img=document.createElement('img');img.src=photo.src;img.alt=photo.alt;img.width=720;img.height=960;img.loading=i<6?'eager':'lazy';img.decoding='async';tile.append(img,text('span',stockLabel(photo),'stock-label'+(photo.inStock?'':' is-out')));grid.append(tile);
 });
}

function stockLabel(photo){return photo.inStock?'In stock':'Out of stock';}
let photoOpener=null;
function openCollectionPhoto(photo,opener){
 const dialog=$('photo-viewer'),image=$('photo-viewer-image'),badge=$('photo-viewer-stock');
 photoOpener=opener;image.src=photo.src;image.alt=photo.alt;
 badge.textContent=stockLabel(photo);badge.classList.toggle('is-out',!photo.inStock);
 dialog.setAttribute('aria-label',photo.alt+' - '+stockLabel(photo));
 dialog.showModal();
}
$('photo-viewer-close').addEventListener('click',()=>$('photo-viewer').close());
$('photo-viewer').addEventListener('click',e=>{if(e.target===$('photo-viewer'))$('photo-viewer').close();});
$('photo-viewer').addEventListener('close',()=>{if(photoOpener?.isConnected)photoOpener.focus();});

let homeCollectionPhotos=null,homeCollectionIndex=0,homeCollectionMoving=false;
function homeCollectionImage(photo){
 const tile=document.createElement('span');tile.className='home-collection-photo';
 const img=document.createElement('img');img.src=photo.src;img.alt='';img.width=720;img.height=960;img.decoding='async';tile.append(img);return tile;
}
function initHomeCollection(){
 if(homeCollectionPhotos)return;
 homeCollectionPhotos=[...collectionPhotos,...chooriyanPhotos];
 for(let i=homeCollectionPhotos.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[homeCollectionPhotos[i],homeCollectionPhotos[j]]=[homeCollectionPhotos[j],homeCollectionPhotos[i]];}
 const track=$('home-collection-track');
 homeCollectionPhotos.slice(0,5).forEach(p=>track.append(homeCollectionImage(p)));
 homeCollectionIndex=5;
}
function rollHomeCollection(){
 const track=$('home-collection-track'),card=$('home-collection-card');
 if(!homeCollectionPhotos||homeCollectionMoving||activeTab!=='home'||document.hidden||$('photo-viewer').open||window.matchMedia('(prefers-reduced-motion: reduce)').matches)return;
 if(card.matches(':hover')||card.contains(document.activeElement))return;
 const step=track.firstElementChild.getBoundingClientRect().width+8;
 if(!step)return;
 homeCollectionMoving=true;
 const outgoing=track.firstElementChild;
 track.append(homeCollectionImage(homeCollectionPhotos[homeCollectionIndex%homeCollectionPhotos.length]));homeCollectionIndex++;
 const timing={duration:650,easing:'cubic-bezier(.22,.61,.36,1)'};
 const fade=outgoing.animate([{opacity:1},{opacity:0}],timing);
 const movement=track.animate([{transform:'translateX(0)'},{transform:'translateX(-'+step+'px)'}],timing);
 movement.finished.then(()=>{outgoing.remove();fade.cancel();homeCollectionMoving=false;}).catch(()=>{fade.cancel();if(track.children.length>5)track.lastElementChild.remove();homeCollectionMoving=false;});
}
$('home-collection-card').addEventListener('click',()=>{selectCategory('jhumkas');setTab('collection');});
setInterval(rollHomeCollection,1500);
