"""Offline Chatterbox Multilingual inference. This module does not access the network."""
from pathlib import Path
import hashlib
import sys, os, re, wave, io, unicodedata
ROOT=Path(__file__).resolve().parent
from locations import DATA, MODEL
import numpy as np
import onnxruntime as ort
ort.set_default_logger_severity(3)
gpu_enabled = os.getenv("SESIM_CPU","1") == "0" and "CUDAExecutionProvider" in ort.get_available_providers()
if gpu_enabled and os.name == 'nt':
    ort.preload_dlls(directory="")
from tokenizers import Tokenizer
from reading import spoken,Checker,mismatch,time_phrases
RATE=24000

def pcm_bytes(x):
    return (np.clip(x,-1,1)*32767).round().astype('<i2').tobytes()

def make_wav(audio):
    buf=io.BytesIO()
    with wave.open(buf,'wb') as f:
        f.setparams((1,2,RATE,0,'NONE',''))
        f.writeframes(pcm_bytes(audio))
    return buf.getvalue()

def load_wav(path):
    with wave.open(str(path),'rb') as f:
        if (f.getnchannels(),f.getsampwidth(),f.getframerate())!=(1,2,RATE):
            raise ValueError('24 kHz mono WAV gerekli.')
        return np.frombuffer(f.readframes(f.getnframes()),'<i2').astype('f')/32768

def prepare_ref(x):
    # Trim very quiet margins. Use a bounded, high energy section of the selected take.
    x=x.astype('f')
    x=x-np.mean(x)
    peak=np.max(np.abs(x))
    if peak<.009:raise ValueError('Kaydın sesi çok düşük. Mikrofonu kontrol edip yeniden dene.')
    clips=float(np.mean(abs(x)>=.99))
    z=np.sqrt(np.mean(x[:len(x)//480*480].reshape(-1,480)**2,axis=1))
    voiced=np.flatnonzero(z>max(.003, np.percentile(z,98)*.12))
    if voiced.size<65:raise ValueError('Konuşma çok kısa veya sessiz. Doğal bir sesle en az beş saniye konuş.')
    a=max(0,int(voiced[0])-8)*480
    b=min(len(x),(int(voiced[-1])+10)*480)
    clean=x[a:b]
    if len(clean)<3*RATE:raise ValueError('Kayda biraz daha konuşma ekle. Sekiz ile on iki saniye arası idealdir.')
    # Each long take is encoded in overlapping windows later, without changing the source.
    ref=clean.copy()
    ref=ref*(.85/max(np.max(np.abs(ref)),.01))
    return ref.astype('f'),round(clips*100,2),round(len(clean)/RATE,2)

def split_text(text, lang):
    t=unicodedata.normalize('NFC',text.strip())
    t=t.translate(str.maketrans({'’':"'",'“':'"','”':'"','…':'.','–':',','—':',','[':'(',']':')',';':','}))
    t=re.sub(r'(?<![.!?])\n+', '. ',t)
    t=' '.join(t.split())
    if lang=='tr':t=t.replace('İ','i').replace('I','ı')
    t=t.lower()
    if not t or not any(c.isalpha() or c.isdigit() for c in t):raise ValueError('Seslendirmek için bir cümle yaz.')
    parts=[]
    for sentence in re.split(r'(?<=[.!?])\s+',t):
        while len(sentence)>90:
            j=max(sentence.rfind(c,32,89) for c in ',:')
            if j<0:j=sentence.rfind(' ',0,89)
            if j<1:raise ValueError('Uzun bağlantı veya sözcükleri kısaltarak tekrar dene.')
            parts.append(sentence[:j].strip()+',')
            sentence=sentence[j+1:].strip()
        if sentence:
            if sentence[-1] not in '.,!?':sentence+='.'
            parts.append(sentence)
    return parts

class RetrySpeech(Exception): pass

class Speaker:
    def __init__(self):
        p=MODEL
        o=ort.SessionOptions()
        o.intra_op_num_threads=min(6,os.cpu_count() or 4)
        o.inter_op_num_threads=1
        o.log_severity_level=3
        o.add_session_config_entry('session.intra_op.allow_spinning','0')
        def session(name):
            providers=['CPUExecutionProvider']
            if gpu_enabled and 'CUDAExecutionProvider' in ort.get_available_providers() and name=='language_features':
                providers.insert(0,('CUDAExecutionProvider',{'arena_extend_strategy':'kSameAsRequested','cudnn_conv_algo_search':'HEURISTIC'}))
            return ort.InferenceSession(str(p/(name+'.onnx')),sess_options=o,providers=providers)
        self.tok=Tokenizer.from_file(str(p/'tokenizer.json'))
        self.encoder=session('speech_encoder')
        self.embed=session('embed_tokens')
        self.lm=session('language_features')
        self.decode=session('conditional_decoder')
        self.cuda=self.lm.get_providers()[0]=='CUDAExecutionProvider'
        self.out_names=[z.name for z in self.lm.get_outputs()]
        self.keys=[z.name for z in self.lm.get_inputs() if z.name.startswith('past_key_values')]
        self.last=None
        self.checker=None
        self.adapter_path=DATA/"KisiselModel"/"ses.npz"
        self.trained=False
        self.cache=None

    def clear_profile(self):
        self.last=None
        self.cond=None
        self.cache=None
        self.trained=False
        self.A=self.B=None

    def condition(self,refs,progress=lambda *a:None,stop=lambda:False):
        if not isinstance(refs,(list,tuple)): refs=[refs]
        if not refs:raise ValueError('Ses profili için bir kayıt gerekli.')
        keys=tuple(hashlib.sha256(x.tobytes()).digest() for x in refs)
        if keys==self.last:
            progress(f'Ortak ses profili hazır · {len(refs)}/{len(refs)} kayıt',12)
            return self.cond
        features=[]; embeddings=[]; excerpts=[]
        for j,x in enumerate(refs):
            if stop():raise InterruptedError
            progress(f'Ses profili hazırlanıyor · {j+1}/{len(refs)} kayıt',round(12*j/len(refs)))
            data,_,_=prepare_ref(x)
            # Cover the whole take, including the tail of long recordings. Give every
            # recording one vote regardless of its length or the number of windows.
            n=max(1,int(np.ceil(data.size/(10*RATE))))
            width=min(data.size,10*RATE)
            windows=[]
            for start in np.linspace(0,data.size-width,n,dtype=int):
                if stop():raise InterruptedError
                windows.append(self.encoder.run(None,{'audio_values':data[None,start:start+width]}))
            features.append(np.mean([v[0] for v in windows],axis=0))
            embeddings.append(np.mean([v[2] for v in windows],axis=0))
            # Keep speech token and mel pairs together. Pick an active contiguous
            # slice from each reference instead of averaging discrete token IDs.
            _,codes,_,mel=windows[0]
            available=min(codes.shape[1],mel.shape[1]//2)
            size=min(available,max(1,240//len(refs)+int(j<240%len(refs))))
            energy=(data[:available*960]**2).reshape(-1,960).mean(axis=-1) if data.size>=available*960 else np.pad(data**2,(0,available*960-data.size)).reshape(-1,960).mean(axis=-1)
            start=int(np.argmax(np.convolve(np.sqrt(energy),np.ones(size),mode='valid')))
            excerpts.append((codes[:,start:start+size],mel[:,start*2:2*(start+size)]))
        # Match the encoder scale while pooling speaker identity in both stages.
        def pool(items):
            a=np.stack(items)
            m=a.mean(axis=0)
            energy=np.linalg.norm(a,axis=-1,keepdims=True).mean(axis=0)
            return np.ascontiguousarray(m*(energy/np.maximum(1.e-6,np.linalg.norm(m,axis=-1,keepdims=True))),dtype='f')
        acoustic=pool(features)
        speaker=pool(embeddings)
        codes=np.concatenate([v[0] for v in excerpts],axis=1)[:,:240].copy()
        mel=np.concatenate([v[1] for v in excerpts],axis=1)[:,:480].copy()
        self.cond=(acoustic,codes,speaker,mel)
        self.last=keys
        progress(f'Ortak ses profili hazır · {len(refs)}/{len(refs)} kayıt',12)
        return self.cond

    def resemblance(self,y,condition):
        # Compare candidate audio with the normalized speaker centroid, not its text.
        if len(y)<RATE:return -1.
        x=np.ascontiguousarray(y[:10*RATE]*.85/max(.001,float(np.max(abs(y)))),dtype='f')
        a=self.encoder.run(['speaker_embeddings'],{'audio_values':x[None]})[0].ravel()
        b=condition[2].ravel()
        return float(np.dot(a,b)/max(1e-8,np.linalg.norm(a)*np.linalg.norm(b)))

    def synth(self,text,lang,ref,emphasis=.5,progress=lambda *a:None,stop=lambda:False,target=None,check=True,use_adapter=True):
        text=spoken(text) if lang=='en' else text
        pieces=split_text(text,lang)
        condition=self.condition(ref,progress,stop)
        self.trained=False
        self.A=self.B=None
        if use_adapter and lang=='en' and self.adapter_path.exists():
            with np.load(self.adapter_path,allow_pickle=False) as a:
                if len(a['keys']) and set(a['keys'].tolist()).issubset({k.hex() for k in self.last}):
                    self.A,self.B=a['A'],a['B']
                    self.trained=True
        check=bool(lang=='en' and check)
        key=(self.last,tuple(pieces),lang,float(emphasis),self.trained,check)
        if self.cache and self.cache[0]==key:
            _,segments,gaps,checks=self.cache
        else:
            segments=[];gaps=[];checks=[]
            for i,s in enumerate(pieces):
                if stop():raise InterruptedError
                def tick(q,tag=''):
                    progress(f'Bölüm {i+1} / {len(pieces)}{tag}',12+round(81*(i+q)/len(pieces)))
                self.strength=1.
                tick(.02)
                y=self.render_piece(s,lang,condition,float(emphasis),tick,stop)
                if check:
                    tick(.91,' · Sözcükler denetleniyor')
                    if self.checker is None:self.checker=Checker()
                    heard=self.checker.listen(y)
                    err=mismatch(s,heard)
                    if (self.trained or err>0) and not stop():
                        tick(.94,' · İkinci okuma karşılaştırılıyor')
                        try:
                            self.strength=.5
                            altlevel=emphasis if self.trained and not err else (.34 if emphasis>.38 else .55)
                            alt=self.render_piece(s,lang,condition,altlevel,lambda q,tag='':tick(.94,' · İkinci okuma'+tag),stop)
                            if stop():raise InterruptedError
                            other=self.checker.listen(alt)
                            alt_err=mismatch(s,other)
                            if alt_err<err or (alt_err==err and self.trained and self.resemblance(alt,condition)>self.resemblance(y,condition)):
                                y,heard,err=alt,other,alt_err
                        except ValueError:pass
                        finally:self.strength=1.
                    checks.append(dict(expected=s,heard=heard,difference=round(err,3)))
                if i:gaps.append(.12 if pieces[i-1].endswith(',') else .24)
                segments.append(y)
            self.cache=key,segments,gaps,checks
        if stop():raise InterruptedError
        progress('Süre ve duraklamalar ayarlanıyor' if target else 'Ses hazırlanıyor',96)
        self.checks=checks
        y,self.natural=time_phrases(segments,gaps,target)
        return y*min(3,.94/np.max(abs(y)))

    def render_piece(self,s,lang,condition,emphasis,tick,stop,depth=0):
        for attempt in range(2):
            if stop():raise InterruptedError
            def step(q):
                tick(q,' · Yeniden deneniyor' if attempt or depth else '')
            try:
                y=self.one(s,lang,condition,emphasis,step,stop,attempt)
                if not np.isfinite(y).all() or len(y)<RATE*.22 or abs(y).max()<.001:
                    raise RetrySpeech()
                n=min(350,len(y)//2)
                y[:n]*=np.linspace(0,1,n)
                y[-n:]*=np.linspace(1,0,n)
                return y
            except RetrySpeech:
                pass
        # Keep successful sentences. Subdivide only the failed sentence and
        # regenerate with the very same pooled voice, never a single fallback.
        words=s.split()
        if depth<2 and len(words)>=4:
            if stop():raise InterruptedError
            mid=min(range(2,len(words)-1),key=lambda n:abs(n-len(words)/2)-(2 if words[n-1].endswith(',') else 0))
            a=' '.join(words[:mid]).rstrip('.,')+','
            b=' '.join(words[mid:])
            return np.concatenate([self.render_piece(a,lang,condition,emphasis,tick,stop,depth+1),
                                   np.zeros(int(RATE*.1),dtype='f'),
                                   self.render_piece(b,lang,condition,emphasis,tick,stop,depth+1)])
        raise ValueError('Tekrar denemelerine rağmen bu bölüm okunamadı: '+s[:80])

    def one(self,s,lang,condition,emphasis,tick,stop,attempt=0):
        cond,pre,spk,feat=condition
        ids=np.array([self.tok.encode('['+lang+']'+s).ids],dtype='int64')
        pos=np.where(ids>=6561,0,np.arange(ids.size)[None]-1).astype('int64')
        intensity=np.array([emphasis if not attempt else .36],dtype='f')
        penalty=1.2 if not attempt else 1.32
        past={k:np.empty((1,16,0,64),dtype='f') for k in self.keys}
        tokens=[]
        used={6561}
        limit=min(600,max(105,int(len(s)*3.7+65)))
        for i in range(limit):
            if stop():raise InterruptedError
            emb=self.embed.run(None,dict(input_ids=ids,position_ids=pos,exaggeration=intensity))[0]
            if not i:
                emb=np.concatenate([cond,emb],axis=1)
                width=emb.shape[1]
            mask=np.ones((1,width+i),'int64')
            if self.cuda:
                bind=self.lm.io_binding()
                bind.bind_cpu_input('inputs_embeds',emb)
                bind.bind_cpu_input('attention_mask',mask)
                for k,t in past.items():
                    if i:bind.bind_ortvalue_input(k,t)
                    else:bind.bind_cpu_input(k,t)
                for name in self.out_names:bind.bind_output(name,'cuda')
                self.lm.run_with_iobinding(bind)
                out,*states,hidden=bind.get_outputs()
                hidden=hidden.numpy()
                logits=out.numpy()
            else:
                logits,*states,hidden=self.lm.run(None,dict(inputs_embeds=emb,attention_mask=mask,**past))
            a=logits[0,-1].copy()
            if self.trained:
                h=hidden[0,-1]
                h=h*(32./max(float(np.linalg.norm(h)),1e-8))
                z=np.einsum('i,ij->j',h,self.A)
                adj=np.einsum('i,ij->j',z,self.B)
                a+=self.strength*np.clip(adj,-1.5,1.5)
            idx=list(used)
            a[idx]=np.where(a[idx]<0,a[idx]*penalty,a[idx]/penalty)
            if attempt and len(tokens)>3:
                # A second decoding path suppresses recently repeated trigrams.
                for n in range(2,len(tokens)):
                    if tokens[n-2:n]==tokens[-2:]:a[tokens[n]]=-np.inf
            token=int(a.argmax())
            if token==6562:break
            tokens.append(token)
            if len(tokens)>=24 and any(tokens[-k:]==tokens[-2*k:-k]==tokens[-3*k:-2*k] for k in range(8, min(36,len(tokens)//3)+1)):
                raise RetrySpeech()
            used.add(token)
            ids=np.array([[token]],dtype='int64')
            pos=np.array([[i+1]],dtype='int64')
            past=dict(zip(self.keys,states))
            if i%6==0:tick(.04+min(.78,.78*(i+1)/(len(s)*1.85+12)))
        else:raise RetrySpeech()
        if not tokens:raise RetrySpeech()
        tick(.88)
        audio=self.decode.run(None,dict(speech_tokens=np.concatenate([pre,np.array([tokens],dtype='int64')],axis=1),speaker_embeddings=spk,speaker_features=feat))[0]
        return np.asarray(audio,dtype='f').reshape(-1).copy()
