"""Text preparation, offline recognition checks and sample-accurate, pitch-preserving timing."""
import difflib,math,os,re,sys,subprocess
from pathlib import Path
import numpy as np
from locations import ENGLISH
from imageio_ffmpeg import get_ffmpeg_exe
SR=24000
BASE='zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split()
TENS='zero ten twenty thirty forty fifty sixty seventy eighty ninety'.split()
def number(n):
    if n<20:return BASE[n]
    if n<100:return TENS[n//10]+(' '+BASE[n%10] if n%10 else '')
    for k,name in ((10**9,'billion'),(10**6,'million'),(1000,'thousand'),(100,'hundred')):
        if n>=k:return number(n//k)+' '+name+(' '+number(n%k) if n%k else '')
def read_number(m):
    z=m[0].replace(',','')
    n,sep,dec=z.partition('.')
    out=' '.join(BASE[int(k)] for k in n) if len(n)>10 or n.startswith('0') else number(int(n))
    if sep:out+=' point '+' '.join(BASE[int(k)] for k in dec)
    return ' '+out+' '
def spoken(s):
    s=s.replace('’',"'")
    s=re.sub(r'(?<=\d)(?=[a-zA-Z])',' ',s)
    s=re.sub(r'(?i)\b(snore\s*scope|yamnet|matlab|wi-fi|github|stft|fft|tcp|pcm|rms|dbfs|khz|hz|ms|id|cpu|gpu|api|usb|ai|wav)\b',lambda m:{
        'snorescope':'snore scope','yamnet':'yam net','matlab':'mat lab','wi-fi':'why fi','github':'git hub',
        'stft':'S T F T','fft':'F F T','tcp':'T C P','pcm':'P C M','rms':'R M S','dbfs':'decibels full scale','khz':'kilohertz','hz':'hertz','ms':'milliseconds','id':'I D','cpu':'C P U','gpu':'G P U','api':'A P I','usb':'U S B','ai':'A I','wav':'wave'}[re.sub(r'\s','',m[0].lower())],s)
    s=re.sub(r'\d+(?:,\d{3})*(?:\.\d+)?',read_number,s)
    s=s.replace('%',' percent ').replace('&',' and ').replace('+',' plus ')
    s=re.sub(r'[ \t]+',' ',s)
    return re.sub(r'\s+([.!?,;:])',r'\1',s).strip()

def words(s):
    s=spoken(s.lower().replace('-',' ')).lower()
    s=re.sub(r'\b(?:a|an)\s+hundred\b','one hundred',s)
    return re.findall(r"[a-z]+",s)
def mismatch(expected,actual):
    a,b=words(expected),words(actual)
    matcher=difflib.SequenceMatcher(None,a,b,autojunk=False)
    wrong=sum(max(j-i,l-k) for op,i,j,k,l in matcher.get_opcodes() if op!='equal')
    return wrong/max(len(a),1)

class Checker:
    def __init__(self):
        os.environ['HF_HUB_OFFLINE']='1'
        from faster_whisper import WhisperModel
        from scipy.signal import resample_poly
        self.resample=resample_poly
        self.asr=WhisperModel(str(ENGLISH),device='cpu',compute_type='int8',cpu_threads=4,local_files_only=True)
    def listen(self,x):
        a,_=self.asr.transcribe(self.resample(x.astype('f'),2,3),language='en',beam_size=4,
                     temperature=0,condition_on_previous_text=False,without_timestamps=True)
        return ' '.join(s.text.strip() for s in a)

def _tempo(x,rate,alternate=False):
    args=[get_ffmpeg_exe(),'-nostdin','-hide_banner','-loglevel','error','-f','f32le','-ar',str(SR),'-ac','1','-i','pipe:0','-af',
          (f'rubberband=tempo={rate:.10f}:pitch=1:window=short:formant=preserved' if alternate else f'atempo={rate:.10f}'),'-f','f32le','pipe:1']
    r=subprocess.run(args, input=np.asarray(x,dtype='<f4').tobytes(),capture_output=True,timeout=120,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    if r.returncode:raise ValueError('Süre ayarlanamadı. Yerel ses aracını kontrol et.')
    return np.frombuffer(r.stdout,dtype='<f4').copy()

def fit_duration(audio,target,alternate=False):
    # Stretch phrase rhythm first. Retain the complete voiced signal. Use a short
    # guard on either end and remove only the padding introduced here.
    if target is None:return audio
    need=round(SR*target)
    if need==len(audio):return audio
    guard=int(.14*SR)
    raw=np.pad(audio,(guard,guard))
    speed=len(audio)/need
    for _ in range(3):
        y=_tempo(raw,speed,alternate)
        delta=len(y)-need-round(2*guard/speed)
        active=np.flatnonzero(abs(y)>.005)
        if active.size and active[-1]-active[0]+1>need:
            # A continuous tone can fill the entire phrase. Allow the filter
            # to settle inside the guard samples before selecting the window.
            speed*=(active[-1]-active[0]+1+int(.018*SR))/need
            continue
        if abs(delta)<.04*SR:break
        speed*=len(y)/(need+2*guard/speed)
    if not np.isfinite(y).all() or y.size<1:raise ValueError('Ses süresi düzenlenemedi.')
    a=max(0,(len(y)-need)//2)
    if active.size and active[-1]-active[0]+1<=need:
        a=max(0,int(active[-1])+1-need,min(a,int(active[0])))
    # Check that trimming is confined to the padded margins.
    if any(len(j) and np.max(abs(j))>.018 for j in [y[:a],y[a+need:]]):
        if not alternate:return fit_duration(audio,target,True)
        raise ValueError('Hedef sürede bazı sesler kaybolabilir. Süreyi doğal değere yaklaştır.')
    out=y[a:a+need].copy()
    if len(out)<need:out=np.pad(out,(0,need-len(out)))
    f=min(180,need//4)
    out[:f]*=np.linspace(0,1,f);out[-f:]*=np.linspace(1,0,f)
    return out*min(1,.965/max(1e-6,np.max(np.abs(out))))

def time_phrases(phrases,gaps,target,alternate=False):
    speech=sum(map(len,phrases))/SR
    natural=speech+sum(gaps)
    if target is None:target=natural
    short=sum(min(z,.11) for z in gaps)
    long=sum(.65 if z>=.2 else .32 for z in gaps)
    low=math.ceil((speech/1.29+short)*100)/100
    high=math.floor((speech/.76+long)*100)/100
    if target<low or target>high:
        raise ValueError(f'Bu okuma doğal hızda {natural:.2f} sn sürüyor. Anlaşılırlık için {low:.2f}–{high:.2f} sn seç veya metni değiştir. Ses kesilmedi.')
    used=list(gaps)
    if gaps:
        ratio=(target-natural)/max(.01,(high-natural if target>=natural else natural-low))
        bounds=[(.65 if z>=.2 else .32) if ratio>=0 else min(.11,z) for z in gaps]
        used=[a+min(1,abs(ratio))*(b-a) for a,b in zip(gaps,bounds)]
    gap_samples=[round(v*SR) for v in used]
    need=round(target*SR)
    speaking=need-sum(gap_samples)
    result=[];left=speaking
    for i,p in enumerate(phrases):
        n=round(speaking*len(p)/(SR*speech)) if i+1<len(phrases) else left
        left-=n
        result.append(fit_duration(p,n/SR,alternate))
        if i<len(gap_samples):result.append(np.zeros(gap_samples[i],dtype='f'))
    return np.concatenate(result),round(natural,3)
