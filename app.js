'use strict'
const $=id=>document.getElementById(id)
const icons={mic:'M9 5a3 3 0 016 0v7a3 3 0 01-6 0ZM5 10v2a7 7 0 0014 0v-2M12 19v3M9 22h6',left:'M15 5l-7 7 7 7',right:'M9 5l7 7-7 7',upload:'M12 16V3m-5 5 5-5 5 5M4 14v6h16v-6',download:'M12 3v13m-5-5 5 5 5-5M4 15v6h16v-6',wave:'M2 10v4M6 6v12M10 3v18M14 8v8M18 5v14M22 10v4',play:'M6 4l13 8-13 8z',edit:'M15 5l4 4M4 16l13-13 4 4-13 13-5 1z',power:'M12 2v10M6 5a9 9 0 1012 0',trash:'M4 6h16M9 6V3h6v3M6 6l1 15h10l1-15M10 10v7M14 10v7'}
function icon(k){return '<svg width="19" height="19" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="'+icons[k]+'"/></svg>'}
for(const el of document.querySelectorAll('[data-icon]'))el.insertAdjacentHTML('afterbegin',icon(el.dataset.icon))
const prompts={
  "tr": [
    "Bugün hava biraz serin. Pencereyi açtım, derin bir nefes aldım ve güne güzel bir kahveyle başladım.",
    "Çantamı kapının yanına bırakmıştım. Şimdi düşünüyorum da anahtarlarımı dün akşam hangi cebime koydum acaba?",
    "Yağmur dindiğinde gökyüzünde ince bir ışık belirdi. Islak kaldırımlarda yürüyen insanların gölgeleri uzuyordu.",
    "Biraz daha bekleyelim mi, yoksa hemen çıkalım mı? Eğer şimdi gidersek gün batımını kaçırmayız.",
    "Bugün ilk kez kendi yaptığım uygulamayı çalıştırdım. Sonucu görünce gerçekten çok sevindim!",
    "Sabah dokuzu çeyrek geçe buluşalım. On bir buçuktaki trene yetişmek için bol bol zamanımız olur.",
    "Bir sinyali anlamanın birkaç yolu var. Önce zamana göre nasıl değiştiğine, sonra da hangi frekansları içerdiğine bakabiliriz.",
    "Rüzgâr güçlenince küçük tekne kıyıya doğru döndü. Balıkçılar ağlarını toplarken uzaktaki deniz feneri yandı.",
    "Hayır, onu demek istemedim. Sadece konuyu başından dinlersek birlikte daha iyi bir çözüm bulabiliriz diye düşündüm.",
    "Eski bir fotoğraf buldum. Bahçedeki kiraz ağacının altında dedemle oturmuş, gülerek kameraya bakıyoruz.",
    "Kütüphanenin üçüncü katında sessiz bir köşe var. Ne zaman çalışmak istesem dizüstü bilgisayarımı alıp oraya giderim.",
    "Bu kaydı dinlerken küçük ayrıntılara dikkat et. Bazı sözcükleri uzatıyorum, bazılarınıysa neredeyse hiç durmadan söylüyorum.",
    "Bu kutunun içinden neler çıktı, bir bilsen! Çocukken kaybettiğimi sandığım bütün oyuncaklar buradaymış.",
    "Fırının önünden geçerken taze ekmek kokusu geldi. Ben de eve dönmeden iki tane aldım.",
    "Bu akşamki gösteri kaçta başlayacak? Biletteki küçük yazıyı gözlüksüz seçemiyorum.",
    "Yüksek sesle konuşmana gerek yok. Buradan seni gayet net duyabiliyorum.",
    "Çayın yanına biraz limon ister misin? Şeker de masanın üstündeki küçük kavanozda.",
    "Güneş dağların arkasından yükselirken gölün üstündeki ince sis yavaşça dağıldı.",
    "Önce sağdaki düğmeye dokun. Mavi ışık yanınca kayda başlayabiliriz.",
    "Bütün öğleden sonramı bu bulmacaya ayırdım. Son sözcüğü sen bulabilir misin?",
    "Yolculuk boyunca müzik dinledik, pencereden dışarı baktık ve yeni şehirler keşfettik.",
    "Köprünün öbür ucuna vardığımızda birden yağmur başladı. İkimiz de sırılsıklam olduk!",
    "Kırmızı kalemi bulamadım. İşaretlemek istediğin yerleri kurşun kalemle çizeyim mi?",
    "Gözlerini bir an kapat ve odadaki en uzak sesi duymaya çalış. Nereden geliyor?",
    "Pazar sabahları bisikletle sahile inerim. Dönüşte de köşedeki küçük fırına uğrarım.",
    "Bu tarif dört kişilik. Altı kişi olacaksak malzemeleri yarı yarıya artırmalıyız.",
    "Yeni mikrofonu dün akşam denedim. Düşük frekansları beklediğimden daha iyi yakalıyor.",
    "Tam bir şey söyleyecektim ki telefon çaldı. Konuşmamız yarım kaldı.",
    "Yeşil otobüs birkaç dakika önce duraktan ayrıldı. Bir sonraki için burada bekleyelim.",
    "Ne kadar ilginç! Aynı hikâyeyi üç farklı kişiden dinledim ve üçü de başka türlü anlattı.",
    "İlkbaharda bahçeye küçük bir ağaç diktik. Şimdiden dallarında beyaz çiçekler açtı.",
    "Ekranı biraz büyütür müsün? Sağ alt köşedeki sayıları okumakta zorlanıyorum.",
    "Kuzeye doğru yürürsen eski saat kulesini göreceksin. Müze hemen yanındaki sarı bina.",
    "Kemanın ince sesiyle piyanonun kalın notaları birbirine karıştı. Salon bir anda sessizleşti.",
    "Sıcak çorbayı yavaşça karıştırırken üzerine bir tutam karabiber ve biraz nane ekledim.",
    "Bu sabah unuttuğum şey neydi? Tabii ya, kütüphaneye kitapları geri götürecektim!",
    "Toplantı başlamadan önce kısa bir deneme yapalım. Herkes sesimi duyabiliyor mu?",
    "Yüzme yarışında son birkaç metreye kadar başa baş gittiler. Seyirciler ayağa kalktı.",
    "Uzun bir aradan sonra yeniden yazmaya başladım. Günde bir sayfa bile bana iyi geliyor.",
    "Karanlıkta parlayan bu küçük noktalar yıldız mı, yoksa uzaktan geçen bir uçak mı?",
    "Masanın üstünde üç farklı kablo var. En kısa olanını bilgisayara bağlayalım.",
    "Sabah erkenden yola çıkmaya ne dersin? Böylece öğle sıcağına kalmadan oraya varırız.",
    "Bahçedeki kedi usulca yaklaştı, ayaklarımın dibine kıvrıldı ve mırıldanmaya başladı.",
    "Küçük bir değişiklik büyük bir fark yarattı. İki kaydı sırayla dinleyip karşılaştıralım.",
    "Kalabalığın arasından tanıdık bir ses duydum. Dönüp baktığımda eski bir arkadaşımı gördüm.",
    "Yarınki sınava hazırlanırken önce kolay soruları çözdüm, sonra zor olanlara geri döndüm.",
    "Kimse bu kadar hızlı bir dönüş beklemiyordu. Son saniyede atılan basket maçı değiştirdi.",
    "Çözümü bulduğumu sanmıştım ama bir ayrıntıyı atlamışım. Şu satırı birlikte inceleyelim.",
    "Gölgeler uzuyor, hava serinliyor. Sanırım artık eve dönme vakti geldi.",
    "Telefonu biraz daha uzağa bırakınca nefes sesleri azaldı. Farkı sen de duyuyor musun?",
    "Şimdi derin bir nefes al. Omuzlarını gevşet ve cümleyi rahat bir tempoda tekrar oku.",
    "Sessiz bir yerde kaydettiğimiz bu örnekte, kapının kapanışını bile duyabiliyoruz.",
    "Üçüncü çekmeceyi açınca rengârenk düğmelerle dolu eski bir teneke kutu buldum.",
    "İki dosyanın adları birbirine çok benziyor. En son hangisini kaydetmiştik, hatırlıyor musun?",
    "Dün gece elektrikler kesilince birkaç mum yaktık ve uzun uzun sohbet ettik.",
    "O kadar güzel kokuyor ki daha soğumasını bekleyemeyeceğim. Küçük bir dilim alabilir miyim?",
    "Gün boyunca tuttuğum notları bu akşam düzenleyip kısa bir özet hazırlayacağım.",
    "Aynı cümleyi bu kez biraz daha yavaş söyleyeceğim. Özellikle son kelimeye dikkat et.",
    "Bir fotoğraf bazen yıllar önce duyduğum bir şarkıyı bütün ayrıntılarıyla hatırlatıyor.",
    "Çantada su, harita ve bir el feneri var. Sence başka bir şeye ihtiyacımız olacak mı?",
    "İstasyondan gelen anonsu tam anlayamadım. Trenimiz hangi perondan kalkacakmış?",
    "Bu grafikte yatay eksen zamanı gösteriyor. En yüksek nokta yaklaşık beşinci saniyede.",
    "Her denemeden sonra kısa bir ara verdim. Böylece sesimi zorlamadan bütün metni okuyabildim.",
    "Son kayda geldik! Şimdi ilk örneği tekrar dinleyelim ve aradaki farkı birlikte değerlendirelim."
  ],
  "en": [
    "This morning I opened the window and listened to the city waking up. For a moment, the whole street was quiet.",
    "Could you give me a minute? I want to check the directions before we take the next turn.",
    "The first time I tried this experiment, I had no idea what to expect. The result was a pleasant surprise.",
    "Every sound tells us something. With a microphone and a few lines of code, we can see how it changes over time.",
    "The train leaves at half past seven. If we walk a little faster, we might still have time for breakfast.",
    "I found a little bookshop near the river. The owner told me that the building used to be a cinema.",
    "What makes a good recording? I usually start by closing the door and turning off anything that makes a steady noise.",
    "That was wonderful! I wish you could have seen the look on his face when the lights came back on.",
    "The loud cough surprised me, but the quieter sound was the one that triggered the alarm.",
    "When the score crosses the threshold, the phone stops listening and plays a short warning.",
    "Can you see the difference between the two signals? Look closely at the shape of the waveform.",
    "The strongest peak appears at two hundred and forty-three hertz, just inside the shaded area.",
    "Each window lasts one second. The next one begins four hundred milliseconds later.",
    "We changed the background noise and repeated the experiment with the same group of people.",
    "The first result was encouraging. Still, I wanted to understand why the second test was different.",
    "If you listen carefully, you can hear a short breath just before the room goes quiet again.",
    "Would you like a slice of lemon with your tea? The sugar is in the little jar on the table.",
    "As the sun rose over the hills, a thin layer of mist slowly lifted from the lake.",
    "Touch the button on the right first. When the blue light comes on, we can start recording.",
    "I spent the whole afternoon on this puzzle. Can you figure out the last word?",
    "We listened to music on the road, watched the scenery go by and discovered new towns.",
    "Just as we reached the far end of the bridge, it started pouring. We both got soaked!",
    "I couldn't find the red pen. Shall I underline those passages in pencil instead?",
    "Close your eyes for a moment and listen for the most distant sound in the room. Where is it coming from?",
    "On Sunday mornings I cycle down to the beach. On the way back I stop at a little bakery on the corner.",
    "This recipe serves four. If there are six of us, we should add half as much again.",
    "I tried the new microphone last night. It picks up low frequencies better than I expected.",
    "I was just about to say something when the phone rang and interrupted our conversation.",
    "The green bus left the stop a few minutes ago. Let's wait here for the next one.",
    "How strange! I heard the same story from three different people and each told it differently.",
    "We planted a small tree in the garden last spring. White flowers are already blooming on its branches.",
    "Could you zoom in a little? I'm having trouble reading the numbers in the bottom right corner.",
    "Walk north until you see the old clock tower. The museum is the yellow building right next to it.",
    "The high notes of the violin blended with the deep tones of the piano. The hall fell silent.",
    "I stirred the hot soup slowly and added a pinch of black pepper and some fresh mint.",
    "What was it I forgot this morning? Of course, I was going to return those books to the library!",
    "Let's do a quick sound check before the meeting begins. Can everyone hear me clearly?",
    "They swam side by side until the last few meters of the race. The crowd rose to its feet.",
    "After a long break I started writing again. Even a single page a day makes me feel better.",
    "Are those tiny points of light in the dark sky stars, or is that a plane flying in the distance?",
    "There are three different cables on the desk. Let's connect the shortest one to the computer.",
    "How about leaving early in the morning? That way we can get there before the midday heat.",
    "The cat in the garden crept closer, curled up at my feet and began to purr.",
    "A small change made a big difference. Let's listen to the recordings one at a time and compare them.",
    "I heard a familiar voice in the crowd. When I turned around, I saw an old friend.",
    "While studying for tomorrow's exam I worked through the easy questions first and came back to the harder ones.",
    "Nobody expected such a quick comeback. A basket in the final second changed the game.",
    "I thought I'd found the solution, but I missed one detail. Let's take a closer look at this line together.",
    "The shadows are getting longer and the air is turning cool. I think it's time to head home.",
    "Moving the phone a little farther away reduced the sound of my breathing. Can you hear the difference?",
    "Take a deep breath now. Relax your shoulders and read the sentence again at a comfortable pace.",
    "In this sample recorded in a quiet room, we can even hear the sound of the door closing.",
    "When I opened the third drawer, I found an old tin filled with colorful buttons.",
    "These two files have very similar names. Do you remember which one we saved most recently?",
    "When the power went out last night, we lit a few candles and talked for hours.",
    "It smells so good that I can hardly wait for it to cool. Could I have a little slice?",
    "This evening I'll organize the notes I took throughout the day and put together a short summary.",
    "This time I'll say the same sentence a little more slowly. Pay special attention to the last word.",
    "Sometimes a photograph brings back every detail of a song I heard many years ago.",
    "We have water, a map and a flashlight in the bag. Do you think we'll need anything else?",
    "I didn't quite catch the announcement at the station. Which platform does our train leave from?",
    "The horizontal axis on this graph shows time. The highest point is about five seconds in.",
    "I took a short break after each attempt. That allowed me to read the entire passage without straining my voice.",
    "We've reached the last recording! Let's listen to the first sample again and see what has changed."
  ]
}
let state={refs:[],made:[]},recLang='tr',ttsLang='tr',idx={tr:0,en:0},pending=null,takeURL='',toastId,recording=false,requesting=false,busy=false,loading=false
let stream,ctx,proc,src,clock,startTime,frames=[],samples=0,run=0
let profileReady=false
let preferred=localStorage.getItem('ref')||''
const nameLang=l=>l==='tr'?'Türkçe':'İngilizce'
const secs=n=>String(Math.floor(n/60)).padStart(2,'0')+':'+String(Math.floor(n%60)).padStart(2,'0')
const ref=()=>state.refs.find(r=>r.id===$('source').value)
const path=(id,k='refs')=>'/'+k+'/'+id+'.wav'
function notice(msg){clearTimeout(toastId);$('notice').textContent=msg;$('notice').hidden=false;toastId=setTimeout(()=>$('notice').hidden=true,5500)}
async function api(url,data){
 const res=await fetch(url,data?{method:'POST',headers:{'Content-Type':'application/json','X-Sesim':'1'},body:JSON.stringify(data)}:{cache:'no-store'})
 const result=await res.json()
 if(!res.ok)throw Error(result.error||'İşlem gerçekleştirilemedi.')
 return result
}
function sayError(e){notice(e.message==='Failed to fetch'?'Yerel uygulamaya ulaşılamadı. Baslat.cmd dosyasını aç.':e.message)}
function hint(t,bad=false){$('hint').textContent=t;$('hint').classList.toggle('err',bad)}
function setPrompt(){
 const a=prompts[recLang],k=idx[recLang]
 $('which').textContent='Okuma metni   '+String(k+1).padStart(2,'0')+' / '+a.length
 $('sentence').textContent=a[k]
}
function langButtons(id,l){for(const el of $(id).children){el.classList.toggle('sel',el.dataset.lang===l);el.setAttribute('aria-pressed',el.dataset.lang===l?'true':'false')}}
function setTts(l){ttsLang=l;langButtons('ttsLang',l);$('draft').lang=l;voiceInfo()}
function voiceInfo(){
 const en=ttsLang==='en', trained=Number(state.trained||0)
 $('trainedBadge').hidden=!trained
 $('trainedBadge').textContent='İngilizce model eğitildi · '+trained+' kayıt'
 $('personal').disabled=busy||!trained||!en
 $('check').disabled=busy||!en
 $('settings').hidden=!en
 $('seconds').disabled=busy
 $('auto').disabled=busy
 const r=ref()
 const total=state.refs.length
 const done=state.job?.processed===total&&state.job.total===total&&profileReady
 $('used').textContent=total?(en&&trained&&$('personal').checked?'Kişisel model':'Ortak ses profili')+'   •   '+total+' / '+total+' kayıt'+(done?' işlendi':' kullanılacak'):'Önce kendi sesinden bir örnek kaydet veya yükle.'
 $('refinfo').textContent=r?nameLang(r.lang)+'  ·  '+r.duration+' sn  ·  '+(r.clipped>.4?'Ses kırpılmış olabilir. ':'')+'Bu seçim sadece dinleme ve düzenleme içindir.':'Kaydettiklerin burada listelenir.'
 $('refPlay').disabled=$('refEdit').disabled=!r||recording||requesting
 $('zip').hidden=!state.refs.length
}
function controls(){
 const locked=recording||requesting||loading
 for(const b of [...$('recLang').children,$('back'),$('next'),$('upload')])b.disabled=locked||!!pending
 $('rec').disabled=!!pending||busy||loading;$('upload').disabled=locked||busy||!!pending
 $('source').disabled=locked||busy||!state.refs.length
 $('speak').disabled=locked||busy||!!pending||!state.refs.length||!$('draft').value.trim()
 $('work').hidden=!busy
 $('cancel').disabled=false
 $('draft').disabled=busy
 $('level').disabled=busy
 $('example').disabled=busy
 for(const b of $('ttsLang').children)b.disabled=busy
 $('save').disabled=$('discard').disabled=loading
 voiceInfo()
}
function stopAudio(except){for(const a of document.querySelectorAll('audio'))if(a!==except)a.pause()}
document.addEventListener('play',e=>{if(recording||requesting){e.target.pause();return}stopAudio(e.target)},true)
function updateLibrary(){
 const list=$('source');list.replaceChildren()
 if(!state.refs.length)list.add(new Option('Henüz ses örneği yok',''))
 for(const r of state.refs)list.add(new Option(r.name,r.id))
 if(state.refs.some(r=>r.id===preferred))list.value=preferred
 preferred=list.value
 $('library').textContent=state.refs.length+' kayıt   ·   '+secs(state.refs.reduce((s,r)=>s+r.duration,0))
 $('device').textContent='Yerel  ·  '+state.device
 $('refAudio').pause();$('refAudio').hidden=true
 controls()
}
function showAudio(r,auto=true){
 const a=$('player')
 $('timing').textContent=(r.trained?'Kişisel model':'Ortak profil')+' · '+r.duration.toLocaleString('tr-TR',{minimumFractionDigits:2})+' sn'+(r.seconds?' · Hedef süreye uyarlandı':' · Doğal süre')
 const checks=r.checks||[]
 $('proof').hidden=!checks.length
 $('proof').open=false
 $('summary').textContent=checks.some(c=>c.difference>0)?'Olası sözcük farklarını incele':'Sözcük kontrolü tamamlandı'
 $('report').textContent='Otomatik kontrol telaffuzu garanti etmez. Özellikle isimleri ve sayıları dinle.\n\n'+checks.map(c=>'Beklenen   '+c.expected+'\nDuyulan   '+c.heard).join('\n\n')
 $('complete').textContent=r.profile_size?'Hazır · '+r.profile_size+' kayıt kullanıldı':'Seslendirme hazır'
 $('result').hidden=false
 a.src=path(r.id,'made')
 $('download').href=a.src;$('download').download='Sesim-'+r.id+'.wav'
 if(auto)a.play().catch(()=>notice('Ses hazır. Oynat düğmesine bas.'))
}
function listMade(){
 const items=$('items');items.replaceChildren()
 $('recent').textContent=state.made.length+' ses'
 if(!state.made.length){items.textContent='İlk seslendirmen burada görünecek.';items.className='mut';return}
 items.className=''
 for(const r of state.made){
  const el=document.createElement('div');el.className='item'
  el.innerHTML='<button class="icon" aria-label="Oynat">'+icon('play')+'</button><div class="grow"><strong class="mainText"></strong><small></small></div><div class="actions"><button>Metni al</button><a aria-label="WAV indir">'+icon('download')+' WAV</a><button aria-label="Sil">'+icon('trash')+'</button></div>'
  el.querySelector('strong').textContent=r.text;el.title=r.text
  el.querySelector('small').textContent=[r.voice,nameLang(r.lang),r.duration+' sn',r.date].join('   ·   ')
  const [play,copy,del]=el.querySelectorAll('button')
  const a=el.querySelector('a');a.href=path(r.id,'made');a.download='Sesim-'+r.id+'.wav'
  play.onclick=()=>{if(!recording){showAudio(r);$('player').scrollIntoView({block:'nearest'})}}
  copy.onclick=()=>{if(busy)return;$('draft').value=r.text;setTts(r.lang);count();$('draft').focus()}
  del.onclick=async()=>{if(confirm('Bu seslendirme bilgisayardan silinsin mi?'))try{await api('/delete',{kind:'made',id:r.id});if($('player').src.endsWith(path(r.id,'made'))){$('player').pause();$('result').hidden=true}await reload()}catch(e){sayError(e)}}
  items.appendChild(el)
 }
}
async function reload(){
 state=await api('/state')
 if(state.profile_version!==3)throw Error('Güncel Sesim sürümünü Baslat.cmd ile yeniden aç.')
 const last=state.made.find(x=>x.id===state.job.result)
 profileReady=!!last?.profile_ids&&last.profile_ids.length===state.refs.length&&state.refs.every(r=>last.profile_ids.includes(r.id))
 updateLibrary();listMade()
}
const canvas=$('meter'),g=canvas.getContext('2d')
function draw(b){
 g.clearRect(0,0,820,112)
 const grad=g.createLinearGradient(0,0,820,0);grad.addColorStop(0,'#acaffe');grad.addColorStop(.53,'#c6fcfa');grad.addColorStop(1,'#b7a4ff')
 g.strokeStyle=grad;g.lineWidth=5;g.lineCap='round';g.beginPath()
 for(let j=0;j<90;j++){
  let u=j/90,h=2
  if(b){const k=Math.floor(b.length*u);for(let q=k;q<Math.min(k+Math.ceil(b.length/90),b.length);q+=Math.max(1,Math.floor(b.length/9000)))h=Math.max(h,Math.min(50,Math.abs(b[q])*110))}
  else h=2+Math.pow(Math.sin(j*.105),2)*Math.pow(Math.sin(j*1.17),2)*(24+23*Math.sin(j*.253)**2)
  g.moveTo(5+j*9,56-h);g.lineTo(5+j*9,56+h)
 }g.stroke()
}
function stopMic(){
 ++run;clearInterval(clock)
 if(proc){proc.port.onmessage=null;proc.disconnect();proc=null}
 if(src){src.disconnect();src=null}
 if(stream){stream.getTracks().forEach(t=>{t.onended=null;t.stop()});stream=null}
 if(ctx){ctx.close().catch(()=>{});ctx=null}
 requesting=recording=false
 $('rec').classList.remove('recording');$('rec').innerHTML=icon('mic')+'Kayıt başlat'
 controls()
}
function wave(pcm){
 const h=new ArrayBuffer(44),d=new DataView(h)
 const str=(i,s)=>[...s].forEach((x,j)=>d.setUint8(i+j,x.charCodeAt(0)))
 str(0,'RIFF');d.setUint32(4,36+pcm.byteLength,true);str(8,'WAVEfmt ');d.setUint32(16,16,true)
 d.setUint16(20,1,true);d.setUint16(22,1,true);d.setUint32(24,24000,true);d.setUint32(28,48000,true);d.setUint16(32,2,true);d.setUint16(34,16,true);str(36,'data');d.setUint32(40,pcm.byteLength,true)
 return new Blob([h,pcm],{type:'audio/wav'})
}
function stage(x,fileName=''){
 if(x.length<3*24000||x.length>30*24000){hint('3–30 saniyelik bir kayıt gerekli. Mümkünse 8–12 saniye konuş.',true);return}
 let peak=0,bad=0
 pending=new Int16Array(x.length)
 for(let k=0;k<x.length;k++){const v=Math.abs(x[k]);peak=Math.max(peak,v);if(v>.99)bad++;pending[k]=Math.round(32767*Math.max(-1,Math.min(1,x[k])))}
 draw(x);$('timer').textContent=secs(x.length/24000)
 $('ownVoice').checked=false;takeURL=URL.createObjectURL(wave(pending));$('take').src=takeURL
 $('takeName').value=fileName.slice(0,60)||nameLang(recLang)+' '+(idx[recLang]+1)+' · '+new Date().toLocaleTimeString('tr-TR',{hour:'2-digit',minute:'2-digit',second:'2-digit'})
 $('takeText').value=fileName?'':$('sentence').textContent
 $('takeBox').hidden=false
 if(peak<.03)hint('Ses çok düşük. Mikrofonu yaklaştırıp yeniden deneyebilirsin.',true)
 else if(bad>x.length*.004)hint('Sesin yüksek bölümleri kırpılmış olabilir. Biraz uzaktan tekrar deneyebilirsin.',true)
 else hint(fileName?'Yüklediğin sesin metnini ekleyebilirsin. Boş bırakırsan yalnızca ses örneği olarak saklanır.':'Kaydını dinle. Okuduğun metni kontrol edip “Profile ekle”ye bas.')
 controls()
}
function finishRec(){
 if(!recording)return
 stopMic()
 const x=new Float32Array(samples)
 let k=0;for(const b of frames){x.set(b,k);k+=b.length}
 frames=[]
 stage(x.subarray(0,720000))
}
async function record(){
 if(recording)return finishRec()
 if(requesting){stopMic();hint('Kayıt isteği iptal edildi.');return}
 const id=++run
 stopAudio();frames=[];samples=0;requesting=true;controls()
 $('rec').textContent='İptal';hint('Tarayıcıdan mikrofon izni ver. İzin verince kayıt başlar.')
 try{
  const mic=await navigator.mediaDevices.getUserMedia({video:false,audio:{channelCount:1,noiseSuppression:true,echoCancellation:false,autoGainControl:false}})
  if(id!==run){mic.getTracks().forEach(t=>t.stop());return}
  stream=mic;ctx=new AudioContext({sampleRate:24000});await ctx.resume()
  const code='class Capture extends AudioWorkletProcessor{process(ins){if(ins[0][0])this.port.postMessage(ins[0][0]);return true}}registerProcessor("capture",Capture)'
  const url=URL.createObjectURL(new Blob([code],{type:'text/javascript'}))
  try{await ctx.audioWorklet.addModule(url)}finally{URL.revokeObjectURL(url)}
  if(id!==run)return
  src=ctx.createMediaStreamSource(mic);proc=new AudioWorkletNode(ctx,'capture',{channelCountMode:'explicit',channelCount:1})
  proc.port.onmessage=e=>{if(recording&&id===run){frames.push(e.data);samples+=e.data.length;if(samples>=720000)finishRec()}}
  src.connect(proc);proc.connect(ctx.destination)
  requesting=false;recording=true;controls()
  $('rec').classList.add('recording');$('rec').textContent='Kaydı bitir'
  hint('Şimdi metni oku. Son sözcükten sonra kısa bir an bekle ve kaydı bitir. En fazla 30 saniye.')
  mic.getAudioTracks()[0].onended=finishRec
  clock=setInterval(()=>{$('timer').textContent=secs(samples/24000);if(samples){let x=frames.slice(-32);let y=new Float32Array(x.length*128);x.forEach((v,i)=>y.set(v,i*128));draw(y)}},65)
 }catch(e){if(id===run){stopMic();hint(e.name==='NotAllowedError'?'Mikrofon izni kapalı. Tarayıcıdan izin ver veya bir ses dosyası yükle.':'Mikrofon açılamadı. Edge veya Chrome ile dene ya da kayıt yükle.',true)}}
}
function reset(){
 $('take').pause();$('take').removeAttribute('src');$('takeBox').hidden=true
 if(takeURL)URL.revokeObjectURL(takeURL)
 pending=null;takeURL='';$('timer').textContent='00:00';draw();controls()
}
async function upload(e){
 const f=e.target.files[0];e.target.value=''
 if(!f)return
 if(f.size>24*1024*1024)return notice('24 MB altında ve en fazla 30 saniyelik bir kayıt seç.')
 loading=true;controls();stopAudio()
 try{
  const off=new OfflineAudioContext(1,4800,24000)
  const b=await off.decodeAudioData(await f.arrayBuffer())
  if(b.duration>30)return hint('İlk örnek için 30 saniyeyi aşmayan bir ses dosyası seç.',true)
  const x=new Float32Array(b.length)
  for(let c=0;c<b.numberOfChannels;c++){let a=b.getChannelData(c);for(let i=0;i<a.length;i++)x[i]+=a[i]/b.numberOfChannels}
  stage(x,f.name.replace(/\.[^.]+$/,'')||'Ses örneği')
 }catch{hint('Ses dosyası açılamadı. WAV veya MP3 dene.',true)}
 finally{loading=false;controls()}
}
async function saveRef(){
 if(!pending)return
 loading=true;controls()
 try{
  const a=new Uint8Array(pending.buffer);let raw=''
  for(let i=0;i<a.length;i+=16384)raw+=String.fromCharCode(...a.subarray(i,i+16384))
  if(!$('ownVoice').checked){notice('Kaydın kendi sesin olduğunu onayla.');return}
  const r=await api('/ref',{own_voice:true,name:$('takeName').value,lang:recLang,text:$('takeText').value,pcm:btoa(raw)})
  preferred=r.id;localStorage.setItem('ref',preferred)
  const read=$('takeText').value===$('sentence').textContent
  reset();await reload()
  if(read){idx[recLang]=(idx[recLang]+1)%prompts[recLang].length;setPrompt()}
  setTts(recLang)
  hint('Kaydın ortak profile eklendi. Şimdi metnini yazabilir veya veri setin için yeni bir örnek okuyabilirsin.')
  $('draft').focus()
 }catch(e){hint(e.message,true);sayError(e)}finally{loading=false;controls()}
}
function readSeconds(){
 const str=$('seconds').value.trim()
 if(!str)return null
 if(!/^\d{1,3}([,.]\d{1,2})?$/.test(str))return NaN
 const t=Number(str.replace(',','.'))
 return t>=.5&&t<=600?t:NaN
}
function estimate(){
 const n=$('draft').value.trim().split(/\s+/).filter(Boolean).length
 const t=readSeconds()
 const el=$('estimate')
 const rate=t>0?n*60/t:0
 const strange=n>=5&&t>0&&(rate<78||rate>195)
 el.className=strange||Number.isNaN(t)?'warn':''
 el.textContent=Number.isNaN(t)?'0,5–600 saniye arasında bir sayı gir. Örnek 7,5':n?
 n+' kelime · '+(t?Math.round(rate)+' kelime/dk'+(strange?' · Bu süre zorlayıcı olabilir.':''):'Tahmini süre '+Math.max(1,Math.round(n*60/165))+'–'+Math.max(2,Math.ceil(n*60/110))+' sn · Otomatik'):'Boş bırakırsan metin doğal hızında okunur.'
}
function count(){estimate();$('len').textContent=$('draft').value.length+' / 1500';controls()}
async function monitor(){
 busy=true;controls()
 try{
  for(;;){
   const j=await api('/job')
   if(j.active&&j.total)$('used').textContent='Ses profili   •   '+(j.processed===j.total?j.total+' / '+j.total+' kayıt işlendi':j.total+' kaydın tamamı hazırlanıyor')
   $('job').textContent=j.msg||'Hazırlanıyor';$('progress').value=j.n||0
   if(!j.active){
    await reload()
    if(j.error){$('tip').textContent=j.error;$('tip').className='err';notice(j.error)}
    else if(j.result){const r=state.made.find(a=>a.id===j.result);if(r){showAudio(r);$('tip').textContent='Seslendirme bilgisayarına kaydedildi. Dinlemek için oynatabilir, WAV olarak indirebilirsin.'}}
    else notice('İşlem durduruldu.')
    return
   }
   await new Promise(r=>setTimeout(r,480))
  }
 }catch(e){sayError(e)}
 finally{busy=false;controls()}
}
async function speak(){
 const seconds=readSeconds()
 if(Number.isNaN(seconds)){notice('Geçerli bir süre yaz. Örnek 7,5');$('seconds').focus();return}
 if($('speak').disabled)return
 busy=true;profileReady=false;controls();stopAudio();$('result').hidden=true;$('tip').className=''
 $('tip').textContent='İlk çalıştırmada model ve ses profili hazırlanır. Sözcük kontrolü ek süre alabilir.'
 $('job').textContent='Başlatılıyor';$('progress').value=0
 try{await api('/generate',{seconds,check:$('check').checked,personal:$('personal').checked,lang:ttsLang,text:$('draft').value,level:Number($('level').value)/100});await monitor()}
 catch(e){busy=false;controls();sayError(e)}
}
$('rec').onclick=record
$('upload').onclick=()=>$('file').click()
$('file').onchange=upload
$('save').onclick=saveRef
$('discard').onclick=()=>{reset();hint('Hazır olduğunda yeniden kayıt yapabilirsin.')}
for(const b of $('recLang').children)b.onclick=()=>{recLang=b.dataset.lang;langButtons('recLang',recLang);setPrompt()}
for(const b of $('ttsLang').children)b.onclick=()=>setTts(b.dataset.lang)
function choose(dir){let n=prompts[recLang].length;idx[recLang]=(idx[recLang]+dir+n)%n;setPrompt()}
$('back').onclick=()=>choose(-1);$('next').onclick=()=>choose(1)
$('source').onchange=()=>{preferred=$('source').value;localStorage.setItem('ref',preferred);$('refAudio').pause();$('refAudio').hidden=true;controls()}
$('refPlay').onclick=()=>{const a=$('refAudio');if(!a.paused){a.pause();return}a.src=path(ref().id);a.hidden=false;a.play().catch(()=>notice('Kayıt açılamadı.'))}
$('refEdit').onclick=()=>{
 const r=ref();$('editName').value=r.name;$('editText').value=r.text;$('editLang').value=r.lang
 $('raw').href=path(r.id);$('raw').download='Sesim-Kayit-'+r.id+'.wav'
 $('edit').showModal()
}
$('editForm').onsubmit=async e=>{e.preventDefault()
 try{await api('/edit',{id:ref().id,name:$('editName').value,text:$('editText').value,lang:$('editLang').value});$('edit').close();await reload()}catch(e){$('edit').close();sayError(e)}}
$('closeEdit').onclick=()=>$('edit').close()
$('remove').onclick=async()=>{if(confirm('Ses örneği ve metni silinsin mi? Eğitimde kullanılan kayıtlardan birini silersen kişisel model de silinir. Eski seslendirmelerin korunur.')){
 $('edit').close()
 try{await api('/delete',{kind:'refs',id:ref().id});await reload()}catch(e){sayError(e)}
}}
$('draft').oninput=count
$('personal').onchange=voiceInfo
$('seconds').oninput=estimate
$('auto').onclick=()=>{$('seconds').value='';estimate()}

$('level').oninput=()=>$('val').textContent=$('level').value
$('example').onclick=()=>{
 if($('draft').value.trim()&&!confirm('Mevcut metni örnek metinle değiştirmek ister misin?'))return
 $('draft').value=ttsLang==='tr'?'Merhaba. Bugün sana kısa bir hikâye anlatmak istiyorum. Her şey bir yaz sabahı başladı.':'Hello. I want to tell you a short story. It all started on a sunny morning.'
 count();$('draft').focus()
}
$('speak').onclick=speak
$('cancel').onclick=async()=>{try{$('cancel').disabled=true;await api('/cancel',{});$('job').textContent='Durduruluyor…'}catch(e){sayError(e)}}
$('exit').onclick=async()=>{
 if(busy)return notice('Önce seslendirmeyi durdur.')
 if((pending||recording||requesting)&&!confirm('Kaydetmediğin örnek kaybolacak. Çıkmak istiyor musun?'))return
 try{stopMic();reset();stopAudio();await api('/exit',{});document.body.innerHTML='<main class="wrap head"><h1>Sesim kapatıldı.</h1><p>Sekmeyi kapatabilirsin. Tekrar açmak için Baslat.cmd dosyasına çift tıkla.</p></main>'}catch(e){sayError(e)}
}
window.addEventListener('beforeunload',e=>{if(recording||pending){e.preventDefault();e.returnValue=''}})
window.addEventListener('pagehide',()=>{if(recording||requesting)stopMic()})
setPrompt();draw();count()
reload().then(()=>{
 for(const lang of ['tr','en']){
  const k=prompts[lang].findIndex(t=>!state.refs.some(r=>r.text===t))
  if(k>=0)idx[lang]=k
 }
 if(ref()){recLang=ref().lang;langButtons('recLang',recLang);setTts(recLang)}
 setPrompt()
 if(state.job.active)monitor()
 else if(profileReady){const last=state.made.find(r=>r.id===state.job.result);if(last){showAudio(last,false);$('draft').value=last.text;$('seconds').value=last.seconds||'';setTts(last.lang);count()}}
}).catch(sayError)

$('zip').addEventListener('click',e=>{if(!confirm('ZIP dosyası ses kayıtlarını ve metinlerini içerir. Özel bir klasöre kaydet ve paylaşma. Devam edilsin mi?'))e.preventDefault()})
