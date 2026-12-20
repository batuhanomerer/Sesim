"""Sesim, a single-user loopback application. No media is sent off this computer."""
from pathlib import Path
import os,sys,webbrowser,uuid,json,time,zipfile,io,csv,threading,re,base64,traceback
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from urllib.parse import urlparse
from datetime import datetime
from voice import ROOT,Speaker,np,RATE,make_wav,load_wav,prepare_ref,gpu_enabled

from locations import DATA
home=DATA
refs=home/'Kayitlar'
made=home/'Seslendirmeler'
for folder in (refs,made):folder.mkdir(parents=True,exist_ok=True)
lock=threading.RLock()
cancel=threading.Event()
job={'active':False}
engine=None
weights=home/'KisiselModel'/'ses.npz'
def training_count():
    if not weights.exists():return 0
    with np.load(weights,allow_pickle=False) as a:
        keys=set(a['keys'].tolist())
    import hashlib
    live={hashlib.sha256(load_wav(r).tobytes()).hexdigest() for r in refs.glob('*.wav')}
    return len(keys) if keys.issubset(live) else 0
def fresh():return datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:8]
def clean_id(value):
    if not isinstance(value,str) or not re.fullmatch(r'\d{8}_\d{6}_[0-9a-f]{8}',value):raise ValueError('Geçersiz kayıt.')
    return value
def meta(folder,id):
    p=folder/(clean_id(id)+'.json')
    if not p.exists():raise ValueError('Kayıt bulunamadı.')
    return json.loads(p.read_text(encoding='utf8'))
def entries(folder):
    return [meta(folder,f.stem) for f in sorted(folder.glob('*.json'),reverse=True) if f.with_suffix('.wav').is_file()]
def write(folder,info):
    p=folder/(info['id']+'.json')
    p.with_suffix('.tmp').write_text(json.dumps(info,ensure_ascii=False,indent=2),encoding='utf8')
    p.with_suffix('.tmp').replace(p)
def save(folder,info,x):
    info.update(id=fresh(),duration=round(len(x)/RATE,2),date=datetime.now().strftime('%d.%m.%Y %H:%M'))
    with lock:
        (folder/(info['id']+'.wav')).write_bytes(make_wav(x))
        write(folder,info)
    return info['id']
def state():
    with lock:
        return dict(profile_version=3,trained=training_count(),refs=entries(refs),made=entries(made),job=job.copy(),device=('GPU' if (engine.cuda if engine else gpu_enabled) else 'CPU'))
def export():
    mem=io.BytesIO()
    with lock,zipfile.ZipFile(mem,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=2) as z:
        table=io.StringIO()
        w=csv.writer(table,delimiter='|')
        rows=[]
        for r in entries(refs):
            name=r['id']+'.wav'
            z.write(refs/name,'wavs/'+name)
            rows.append(dict(audio='wavs/'+name,text=r['text'],language=r['lang'],duration=r['duration'],name=r['name']))
            if r['text']:w.writerow([r['id'],r['text'].replace('|',' '),r['text'].replace('|',' ')])
        z.writestr('metadata.csv',table.getvalue().encode('utf8'))
        z.writestr('manifest.jsonl',''.join(json.dumps(row,ensure_ascii=False)+'\n' for row in rows).encode('utf8'))
        z.writestr('README.txt','24 kHz, mono, PCM16. manifest.jsonl tüm kayıtları içerir. metadata.csv yalnızca metni girilen kayıtları, başlıksız kimlik|metin|metin düzeninde içerir. Kayıtları kullanmadan önce okunmuş metinle karşılaştır.'.encode('utf8'))
    return mem.getvalue()
def generate(profile,recording,t,lang,level,seconds,check,personal):
    global engine
    def progress(msg,n):
        with lock:
            job.update(msg=msg,n=max(n,job.get('n',0)))
            if n>=12 and engine is not None:job['processed']=len(engine.last or ())
    try:
        if engine is None:engine=Speaker()
        if cancel.is_set():raise InterruptedError
        y=engine.synth(t,lang,recording,level,progress,cancel.is_set,target=seconds,check=check,use_adapter=personal)
        if seconds is not None and len(y)!=round(seconds*RATE):raise ValueError('Süre ayarlanamadı.')
        checks=engine.checks
        if lang=='en' and check and seconds and not cancel.is_set():
            from reading import mismatch,spoken,time_phrases
            progress('Son okuma kontrol ediliyor',98)
            transcript=engine.checker.listen(y)
            expected=spoken(t)
            err=mismatch(expected,transcript)
            if err>0 and not cancel.is_set():
                progress('İkinci tempo kontrol ediliyor',99)
                try:
                    alternative,_=time_phrases(engine.cache[1],engine.cache[2],seconds,alternate=True)
                    alternative=alternative*min(3,.94/np.max(abs(alternative)))
                    heard=engine.checker.listen(alternative)
                    if mismatch(expected,heard)<err:
                        y,transcript,err=alternative,heard,mismatch(expected,heard)
                except (ValueError,FileNotFoundError):pass
            checks=[dict(expected=expected,heard=transcript,difference=round(err,3))]
        if cancel.is_set():raise InterruptedError
        count=len(engine.last or ())
        if count!=len(profile):raise ValueError('Profilde eksik kayıt var. Sonuç kaydedilmedi.')
        label='Kişisel model' if engine.trained else 'Ortak profil'
        id=save(made,dict(text=t,lang=lang,voice=f'{label} · {count} kayıt',level=level,synthetic=True,
                          trained=engine.trained,checks=checks,seconds=seconds,natural=engine.natural,
                          profile_ids=profile,profile_size=count),y)
        with lock:job.update(active=False,result=id,msg='Sesin hazır.',n=100)
    except InterruptedError:
        with lock:job.update(active=False,msg='İşlem durduruldu.',n=0)
    except Exception as e:
        traceback.print_exc()
        with lock:job.update(active=False,error=str(e) if isinstance(e,ValueError) else 'Ses üretilemedi. Daha kısa bir metin veya başka bir kayıt dene.',n=0)
def action(path,b):
    global engine
    lang=b.get('lang','tr')
    if lang not in ('tr','en'):raise ValueError('Dil seçimi geçersiz.')
    t=str(b.get('text','')).strip()
    if len(t)>1500:raise ValueError('En fazla 1500 karakter kullan.')
    if path=='/ref':
        if b.get('own_voice') is not True:raise ValueError('Yalnızca kendi sesini kaydet ve onayla.')
        if len(entries(refs))>=32:raise ValueError('Profilde en fazla 32 kayıt olabilir.')
        if job.get('active'):raise ValueError('Seslendirme tamamlandıktan sonra kayıt ekleyebilirsin.')
        raw=base64.b64decode(b['pcm'],validate=True)
        if not RATE*2*3<=len(raw)<=RATE*2*30:raise ValueError('3 ile 30 saniye arasında ses kaydı gerekli.')
        a=np.frombuffer(raw,'<i2').astype('f')/32768
        _,clipped,used=prepare_ref(a)
        name=str(b.get('name','')).strip()[:60] or 'Sesim'
        return {'id':save(refs,dict(text=t,name=name,lang=lang,clipped=clipped,usable=used),a)}
    if path=='/edit':
        with lock:
            r=meta(refs,b['id'])
            r.update(name=str(b['name']).strip()[:60] or r['name'],text=t,lang=lang)
            write(refs,r)
        return {}
    if path=='/delete':
        folder={'refs':refs,'made':made}[b['kind']]
        id=clean_id(b['id'])
        with lock:
            if job.get('active'):raise ValueError('Silmeden önce seslendirme işleminin bitmesini bekle.')
            # Removing any training take invalidates its learned identity.
            if folder==refs and weights.exists():
                import hashlib
                with np.load(weights,allow_pickle=False) as a:trained_keys=set(a['keys'].tolist())
                if hashlib.sha256(load_wav(folder/(id+'.wav')).tobytes()).hexdigest() in trained_keys:
                    weights.unlink()
            for suffix in ('.wav','.json'):(folder/(id+suffix)).unlink(missing_ok=True)
            if folder==refs and engine is not None:engine.clear_profile()
        return {}
    if path=='/cancel':
        cancel.set()
        return {}
    if path=='/generate':
        with lock:
            if job.get('active'):raise ValueError('Devam eden bir işlem var.')
            if not t:raise ValueError('Önce bir metin yaz.')
            # The dropdown is for listening and editing only. Even an older UI sending
            # a selected id uses every saved recording in the personal library.
            profile=[r['id'] for r in reversed(entries(refs))]
            if len(profile)>32:raise ValueError('Bir profilde en fazla 32 kayıt kullanılabilir.')
            if not profile:raise ValueError('Önce bir ses örneği kaydet.')
            if len(profile)!=len(list(refs.glob('*.json'))):
                raise ValueError('Bir ses dosyasına ulaşılamadı. Kayıt klasörünü kontrol et.')
            recording=[load_wav(refs/(key+'.wav')) for key in profile]
            level=float(b.get('level',.5))
            if not .2<=level<=.85:raise ValueError('Vurgu ayarı geçersiz.')
            seconds=b.get('seconds')
            if seconds is not None:
                seconds=round(float(seconds),2)
                if not 0.5<=seconds<=600:raise ValueError('Süre 0,5 ile 600 saniye arasında olmalı.')
            check=b.get('check',True) is True
            personal=b.get('personal',True) is True
            cancel.clear()
            job.clear()
            job.update(active=True,processed=0,total=len(profile),msg=('GPU hazırlanıyor · İlk açılış yaklaşık bir dakika sürebilir' if gpu_enabled else 'Model hazırlanıyor') if engine is None else 'Ses hazırlanıyor',n=0)
            threading.Thread(target=generate,args=(profile,recording,t,lang,level,seconds,check,personal),daemon=True).start()
        return {}
    if path=='/exit':
        if job.get('active'):raise ValueError('Önce seslendirmeyi durdur.')
        threading.Thread(target=server.shutdown,daemon=True).start()
        return {}
    raise ValueError('İşlem tanınmadı.')

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def send(self,raw,typ='application/json; charset=utf-8',code=200):
        if isinstance(raw,dict):raw=json.dumps(raw,ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header('Content-Type',typ)
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Cross-Origin-Resource-Policy','same-origin')
        self.send_header('X-Frame-Options','DENY')
        self.send_header('Content-Security-Policy',"default-src 'self'; media-src 'self' blob:; style-src 'self' 'unsafe-inline'; script-src 'self' blob:; object-src 'none'; frame-ancestors 'none'; base-uri 'none'")
        self.send_header('Content-Length',str(len(raw)))
        self.end_headers()
        try:self.wfile.write(raw)
        except OSError:pass
    def valid(self):
        return self.headers.get('Host')==addr and self.headers.get('Origin',url)==url
    def do_GET(self):
        if not self.valid():return self.send({},code=403)
        path=urlparse(self.path).path
        if path=='/':return self.send((ROOT/'index.html').read_bytes(),'text/html; charset=utf-8')
        if path=='/sesim.svg':return self.send((ROOT/'sesim.svg').read_bytes(),'image/svg+xml')
        if path=='/app.js':return self.send((ROOT/'app.js').read_bytes(),'application/javascript; charset=utf-8')
        if path=='/state':return self.send(state())
        if path=='/ping':return self.send({'app':'Sesim'})
        if path=='/job':
            with lock:return self.send(job.copy())
        if path=='/veri-seti.zip' and self.headers.get('Sec-Fetch-Site')=='same-origin':return self.send(export(),'application/zip')
        m=re.fullmatch(r'/(refs|made)/([0-9a-f_]+)\.wav',path)
        if m:
            f=(refs if m[1]=='refs' else made)/(m[2]+'.wav')
            if f.is_file():return self.send(f.read_bytes(),'audio/wav')
        return self.send({},code=404)
    def do_POST(self):
        if not self.valid() or self.headers.get('X-Sesim')!='1':return self.send({},code=403)
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<2600000:raise ValueError('Boyut sınırı aşıldı.')
            b=json.loads(self.rfile.read(n))
            if not isinstance(b,dict):raise ValueError('Veri biçimi geçersiz.')
            self.send(action(self.path,b))
        except (ValueError,KeyError,TypeError) as e:self.send({'error':str(e)},code=400)
        except Exception:
            traceback.print_exc()
            self.send({'error':'İşlem tamamlanamadı. Kayıt klasörünü ve boş alanı kontrol et.'},code=500)
if __name__=='__main__':
    port=int(os.getenv('SESIM_PORT','18763'))
    addr=f'127.0.0.1:{port}'
    url='http://'+addr
    auto='--no-browser' not in sys.argv
    try:server=ThreadingHTTPServer(('127.0.0.1',port),Handler)
    except OSError:
        import urllib.request
        if auto and json.load(urllib.request.urlopen(url+'/ping',timeout=2)).get('app')=='Sesim':
            webbrowser.open(url);sys.exit(0)
        raise
    print('Sesim  |  '+url,flush=True)
    if auto:webbrowser.open(url)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()
