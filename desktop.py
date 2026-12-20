"""Tını native Windows studio. No localhost server or browser."""
import base64, json, math, os, shutil, sys, threading, time, winsound
from pathlib import Path
from PySide6.QtCore import Qt, QTimer, Signal, QSettings, QSize
from PySide6.QtGui import QColor, QPainter, QIcon, QPixmap, QPen, QLinearGradient
from PySide6.QtWidgets import (QApplication, QWidget, QLabel, QPushButton, QHBoxLayout, QVBoxLayout,
    QComboBox, QPlainTextEdit, QLineEdit, QCheckBox, QFileDialog, QMessageBox, QProgressBar,
    QSlider, QFrame, QScrollArea, QButtonGroup, QSizePolicy)
import numpy as np
import studio as st
from locations import ROOT,CACHE,MODEL
from voice import make_wav,prepare_ref,load_wav,RATE,pcm_bytes

PROMPTS=json.loads((ROOT/"prompts.json").read_text("utf8"))
MANIFEST=json.loads((ROOT/"models.json").read_text("utf8"))
MINT="#abf4d5"
INK="#142f31"
STYLE="""
QWidget{font-family:"Segoe UI";font-size:14px;color:#142f31}
QWidget#base,QScrollArea,QScrollArea>QWidget>QWidget{background:#f1f4ef;border:none}
QFrame#panel{background:white;border:1px solid #dce4dc;border-radius:21px}
QFrame#dark{background:#142f31;border-radius:16px}
QLabel#brand{font-size:30px;font-weight:750;letter-spacing:-1px}
QLabel#heading{font-size:22px;font-weight:680;letter-spacing:-0.6px}
QLabel#minor{color:#5a7372;font-size:13px}
QLabel#key{color:#006e5e;font-size:13px;font-weight:650}
QLabel#light{color:#abf4d5;font-size:12px;font-weight:650;letter-spacing:1px}
QLabel#white{color:#ffffff;font-size:14px}
QLabel#copy{color:#ffffff;font-size:18px;font-weight:550}
QPushButton,QComboBox,QLineEdit,QPlainTextEdit{border:1px solid #d5e1dc;border-radius:10px;padding:9px 12px;background:white;selection-background-color:#007b69}
QComboBox{padding:7px 14px 7px 10px;min-width:80px}
QComboBox::drop-down{border:none;width:20px}
QPushButton{font-weight:600}
QPushButton:hover,QPushButton:checked{background:#d9f4e9;border-color:#86c9b2;color:#00584e}
QPushButton#flat{background:#eef6f2;color:#086957;border:0}
QPushButton#flat:hover{background:#d9efe4}
QPushButton#go{background:#007660;color:white;border:none;font-size:16px;padding:14px}
QPushButton#go:hover{background:#005e50}
QPushButton#stop{background:#fee4d9;color:#a63822;border:none}
QPushButton#arrow{background:#284749;color:#b7f3d8;border:none;font-size:18px;padding:2px 10px}
QPushButton#arrow:hover{background:#426669}
QPushButton:disabled,QPushButton#go:disabled{color:#89a19b;background:#e6eeea;border:none}
QPlainTextEdit{font-size:17px;padding:12px}
QPlainTextEdit:focus,QLineEdit:focus{border:1px solid #00977b}
QProgressBar{border:none;border-radius:4px;background:#e7efea;max-height:7px}
QProgressBar::chunk{background:#00967b;border-radius:3px}
QSlider::groove:horizontal{height:5px;background:#e1eae6;border-radius:2px}
QSlider::sub-page:horizontal{background:#00816c;border-radius:2px}
QSlider::handle:horizontal{background:#00816c;width:16px;margin:-6px 0;border-radius:8px}
QCheckBox{spacing:7px}
QCheckBox::indicator{height:15px;width:15px;border:1px solid #93afa6;border-radius:5px}
QCheckBox::indicator:checked{background:#007660;border:3px solid #b2e0cf;width:11px;height:11px}
"""
def logo():
    pix=QPixmap(160,160);pix.fill(Qt.transparent)
    p=QPainter(pix);p.setRenderHint(QPainter.Antialiasing);p.setBrush(QColor(INK));p.setPen(Qt.NoPen)
    p.drawRoundedRect(0,0,160,160,43,43)
    for i,h in enumerate([23,57,96,42,71,26]):
        p.setPen(QPen(QColor(MINT if i!=4 else '#ffac7f'),12,Qt.SolidLine,Qt.RoundCap))
        p.drawLine(30+20*i,80-h//2,30+20*i,80+h//2)
    p.end();return pix
def label(s='',key='minor'):
    q=QLabel(s);q.setObjectName(key);return q
def button(s,cb,key=''):
    q=QPushButton(s);q.setObjectName(key);q.clicked.connect(lambda:cb());q.setCursor(Qt.PointingHandCursor);return q
def combo(items):
    c=QComboBox();c.addItems(items);return c
def row(*items):
    r=QHBoxLayout();r.setSpacing(9)
    for w in items:
        if w is None:r.addStretch()
        else:r.addWidget(w,1 if isinstance(w,QComboBox) and w.sizePolicy().horizontalPolicy()==QSizePolicy.Ignored else 0)
    return r
def panel(parent,tag='panel',padding=22,gap=13):
    f=QFrame();f.setObjectName(tag);f.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Preferred)
    b=QVBoxLayout(f);b.setContentsMargins(padding,padding,padding,padding);b.setSpacing(gap)
    parent.addWidget(f,1);return b
def bar():
    q=QProgressBar();q.setTextVisible(False);q.setValue(0);q.setFixedHeight(7);return q
class Wave(QWidget):
    def __init__(self):
        super().__init__();self.setFixedHeight(48);self.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Fixed);self.x=None
    def paintEvent(self,e):
        p=QPainter(self);p.setRenderHint(QPainter.Antialiasing)
        n=max(1,self.width()//5)
        if self.x is None or len(self.x)<n:
            a=np.linspace(0,1,n);h=(.07+np.sin(a*63)**2*.75)*(.25+.65*np.sin(8*a)**2)
        else:
            h=np.max(np.abs(self.x[:len(self.x)//n*n].reshape(n,-1)),axis=1)
            h=np.minimum(1,h/max(.03,h.max()))
        for i,k in enumerate(h):
            p.setPen(QPen(QColor(MINT if i<n*.76 else '#ffb592'),2.6,Qt.SolidLine,Qt.RoundCap))
            y=1+int(20*k);p.drawLine(3+i*5,24-y,3+i*5,24+y)
        p.end()
    def set(self,x):
        self.x=x;self.update()
class Window(QWidget):
    installed=Signal(str)
    def __init__(self):
        super().__init__();self.setObjectName('base');self.setWindowTitle("Tını · Ses stüdyosu")
        self.setWindowIcon(QIcon(logo()));self.resize(1110,810);self.setMinimumSize(880,620)
        self.settings=QSettings('Tini','Studio')
        self.pending=self.stream=self.playdata=None;self.running=self.installing=False
        self.frame=[];self.refs=[];self.results=[];self.idx=0
        self.ready=all((CACHE/f).exists() and (CACHE/f).stat().st_size==m['bytes'] for f,m in MANIFEST.items()) and (MODEL/'language_features.onnx').exists()
        outer=QVBoxLayout(self);outer.setContentsMargins(0,0,0,0)
        scroll=QScrollArea();scroll.setWidgetResizable(True);outer.addWidget(scroll)
        base=QWidget();base.setObjectName('base');scroll.setWidget(base)
        container=QVBoxLayout(base);container.setContentsMargins(26,17,26,18);container.setSpacing(15)
        icon=QLabel();icon.setPixmap(logo().scaled(44,44,Qt.KeepAspectRatio,Qt.SmoothTransformation))
        self.device=label('●  Cihazda çalışır','key')
        container.addLayout(row(icon,label("Tını","brand"),label("    /    Ses stüdyosu"),None,self.device,button("Klasörü aç",lambda:os.startfile(st.home),'flat')))
        group=QHBoxLayout();group.setSpacing(18);container.addLayout(group,1)
        l=panel(group);r=panel(group)
        self.recLang=combo(['Türkçe','English']);self.lang=combo(['Türkçe','English'])
        l.addLayout(row(label("Ses profilim","heading"),None,self.recLang))
        self.goals=QButtonGroup(self);self.count=label('','key')
        chips=row(label('Hedef'),None)
        for n in (8,16,32,64):
            b=button(str(n),self.goal);b.setCheckable(True);self.goals.addButton(b,n);chips.addWidget(b)
        self.goals.button(int(self.settings.value('goal',8))).setChecked(True)
        chips.addStretch();chips.addWidget(self.count);l.addLayout(chips)
        self.gauge=bar();l.addWidget(self.gauge)
        d=panel(l,'dark',17,8);self.tag=label('','light')
        self.prev=button('‹',lambda:self.prompt(-1),'arrow');self.next=button('›',lambda:self.prompt(1),'arrow')
        d.addLayout(row(self.tag,None,self.prev,self.next))
        self.line=label('','copy');self.line.setWordWrap(True);self.line.setMinimumHeight(92);d.addWidget(self.line,1)
        self.wave=Wave();self.clock=label('00:00','white')
        d.addLayout(row(self.wave,self.clock))
        self.rec=button('●   Kayda başla',self.record,'go');self.imp=button('Ses yükle',self.import_take)
        l.addLayout(row(self.rec,self.imp))
        self.hint=label('Sadece kendi sesini kaydet. Sessiz bir ortamda 8–12 saniye konuş.');self.hint.setWordWrap(True);l.addWidget(self.hint)
        self.draft=QWidget();db=QVBoxLayout(self.draft);db.setContentsMargins(0,0,0,0)
        self.transcript=QLineEdit();self.transcript.setPlaceholderText("Okuduğun metin (isteğe bağlı)");db.addWidget(self.transcript)
        db.addLayout(row(button('Dinle',lambda:self.play(make_wav(self.pending))),button('Vazgeç',self.discard),button('Ses bana ait · Ekle',self.accept,'flat')))
        l.addWidget(self.draft);self.draft.hide()
        self.refsBox=combo([]);self.refsBox.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Fixed)
        self.zip=button("Veri setini kaydet",self.archive,'flat')
        l.addLayout(row(label('Kayıtlarım','key'),None,self.zip))
        self.rem=button('Sil',lambda:self.remove('refs'));self.listen=button('Dinle',lambda:self.listen_to('refs'))
        l.addLayout(row(self.refsBox,self.listen,self.rem))
        r.addLayout(row(label("Metni seslendir","heading"),None,self.lang))
        self.text=QPlainTextEdit();self.text.setMinimumHeight(146)
        self.text.setPlaceholderText('Sesinle okumak istediğin metni buraya yaz…');r.addWidget(self.text,1)
        self.chars=label();r.addLayout(row(button('Örnek metin',self.example,'flat'),None,self.chars))
        self.duration=QLineEdit();self.duration.setFixedWidth(105);self.duration.setPlaceholderText('Otomatik')
        self.level=QSlider(Qt.Horizontal);self.level.setRange(20,85);self.level.setValue(45)
        self.val=label('45','key');self.level.valueChanged.connect(lambda x:self.val.setText(str(x)))
        r.addLayout(row(label('Süre (sn)'),self.duration,label('  Vurgu'),self.level,self.val))
        self.check=QCheckBox("İngilizceyi denetle");self.check.setChecked(True)
        self.personal=QCheckBox("Kişisel model");self.personal.setChecked(True)
        r.addLayout(row(self.check,None,self.personal))
        self.go=button("",self.start,'go');r.addWidget(self.go)
        self.progress=bar();r.addWidget(self.progress)
        self.status=label("","key");self.status.setWordWrap(True);self.status.setMinimumHeight(38);r.addWidget(self.status)
        self.out=combo([]);self.out.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Fixed)
        self.wav=button("WAV kaydet",self.save_wav,'flat')
        r.addLayout(row(label("Seslendirmeler","key"),None,self.wav))
        self.playout=button("Dinle",lambda:self.listen_to("made"));self.delout=button("Sil",lambda:self.remove('made'))
        r.addLayout(row(self.out,self.playout,self.delout))
        self.foot=label();container.addLayout(row(self.foot,None,label('Tını   /   2.0')))
        self.refresh()
        if self.refs and self.refs[0]['lang']=='en':self.recLang.setCurrentIndex(1);self.lang.setCurrentIndex(1)
        self.recLang.currentIndexChanged.connect(lambda:self.prompt())
        self.lang.currentIndexChanged.connect(self.controls)
        self.text.textChanged.connect(self.measure);self.measure();self.prompt()
        self.timer=QTimer(self);self.timer.timeout.connect(self.tick);self.timer.start(140)
        self.installed.connect(self.after_install)
        self.status.setText('Her okumada profilindeki tüm kayıtlar kullanılır.' if self.ready else 'İlk kurulumda yaklaşık 1,7 GB model indirilir.')
    def goal(self):
        n=self.goals.checkedId();self.settings.setValue('goal',n)
        self.gauge.setValue(min(100,int(len(self.refs)*100/n)))
        self.count.setText(f"{len(self.refs)} / {n}")
    def prompt(self,step=0):
        a=PROMPTS[['tr','en'][self.recLang.currentIndex()]]
        self.idx=(self.idx+step)%64 if step else next((k for k,t in enumerate(a) if not any(t==r['text'] for r in self.refs)),0)
        self.tag.setText(f"OKUMA   {self.idx+1:02d}  /  64");self.line.setText(a[self.idx])
    def example(self):
        if self.text.toPlainText().strip() and QMessageBox.question(self,'Örnek','Yazdığın metin değiştirilsin mi?')!=QMessageBox.Yes:return
        self.text.setPlainText(["Merhaba, bugün kendi sesimle kısa bir hikâye anlatacağım.","Hello world. Welcome to my studio."][self.lang.currentIndex()])
    def measure(self):
        s=self.text.toPlainText();self.chars.setText(f"{len(s.split())} kelime   ·   {len(s)} / 1500")
    def refresh(self):
        data=st.state();self.refs=data['refs'];self.results=data['made'];self.trained=data['trained']
        self.refsBox.clear();self.out.clear()
        for r in self.refs:self.refsBox.addItem(f"{r['name'][:20]}  ·  {r['duration']:g} sn",r['id'])
        for r in self.results:self.out.addItem(f"{r['duration']:g} sn  ·  {r['text'][:22]}",r['id'])
        if not self.refs:self.refsBox.setPlaceholderText('Henüz kayıt yok')
        if not self.results:self.out.setPlaceholderText('Henüz seslendirme yok')
        self.personal.setText(f"Kişisel model ({self.trained})" if self.trained else 'Kişisel model yok')
        self.foot.setText(f"{len(self.refs)} kayıt   ·   {sum(r['duration'] for r in self.refs):.1f} sn    /    {data['device']}    /    24 kHz WAV")
        self.goal();self.controls()
    def controls(self):
        busy=self.running or self.installing
        free=not busy and self.stream is None and self.pending is None
        for w in [self.imp,self.recLang,self.prev,self.next,self.lang,self.level,self.text,self.duration]:w.setEnabled(free)
        self.rec.setEnabled((free and len(self.refs)<64) or self.stream is not None)
        self.check.setEnabled(free and self.lang.currentIndex()==1)
        self.personal.setEnabled(self.check.isEnabled() and bool(self.trained))
        self.go.setEnabled(free or self.running)
        self.go.setText("Durdur" if self.running else "Sesimle oku" if self.ready else "Kuruluyor…" if self.installing else "Modelleri indir")
        for w in [self.rem,self.listen,self.zip]:w.setEnabled(free and bool(self.refs))
        for w in [self.delout,self.playout,self.wav]:w.setEnabled(free and bool(self.results))
    def warn(self,e):QMessageBox.warning(self,"Tını",str(e))
    def play(self,data):
        try:
            self.playdata=data;threading.Thread(target=winsound.PlaySound,args=(data,winsound.SND_MEMORY),daemon=True).start()
        except Exception as e:self.warn(e)
    def listen_to(self,kind):
        folder,box=(st.refs,self.refsBox) if kind=='refs' else (st.made,self.out)
        path=folder/(box.currentData()+'.wav')
        winsound.PlaySound(str(path),winsound.SND_FILENAME|winsound.SND_ASYNC|winsound.SND_NODEFAULT)
        self.wave.set(load_wav(path))
    def remove(self,kind):
        box=self.refsBox if kind=='refs' else self.out
        msg='Seçili ses silinsin mi?'
        if kind=='refs' and self.trained:msg+=' Eğitimde kullanıldıysa kişisel model de kaldırılır.'
        if QMessageBox.question(self,'Sil',msg)!=QMessageBox.Yes:return
        winsound.PlaySound(None,0)
        try:st.action('/delete',dict(kind=kind,id=box.currentData()));self.wave.set(None);self.refresh();self.prompt()
        except Exception as e:self.warn(e)
    def archive(self):
        dest=QFileDialog.getSaveFileName(self,'Özel veri setini kaydet','Tini-Profil.zip','ZIP (*.zip)')[0]
        if dest:Path(dest).write_bytes(st.export())
    def save_wav(self):
        dest=QFileDialog.getSaveFileName(self,'Sesi kaydet','Tini-'+self.out.currentData()+'.wav','WAV (*.wav)')[0]
        if dest:shutil.copyfile(st.made/(self.out.currentData()+'.wav'),dest)
    def record(self):
        if self.stream is not None:
            self.finish_take();return
        try:
            import sounddevice as sd
            winsound.PlaySound(None,0)
            self.frame=[];self.fs=int(sd.query_devices(kind='input')['default_samplerate'])
            stream=sd.InputStream(samplerate=self.fs,channels=1,dtype='float32',
                callback=lambda data,n,clock,status:self.frame.append(data[:,0].copy()))
            stream.start();self.stream=stream;self.began=time.monotonic()
            self.rec.setText("■   Durdur");self.controls()
        except Exception as e:self.warn("Mikrofon açılamadı. Windows mikrofon iznini kontrol et.\n"+str(e))
    def finish_take(self):
        stream=self.stream;self.stream=None;self.rec.setText('●   Kayda başla')
        try:
            stream.stop();stream.close()
            if not self.frame:raise ValueError("Mikrofondan ses gelmedi.")
            self.review(np.concatenate(self.frame)[:self.fs*30],self.fs,self.line.text())
        except Exception as e:self.warn(e);self.discard()
        self.frame=[];self.controls()
    def import_take(self):
        src=QFileDialog.getOpenFileName(self,"Kendi kaydını aç","","Ses (*.wav *.mp3 *.flac *.ogg)")[0]
        if not src:return
        try:
            import soundfile as sf
            with sf.SoundFile(src) as f:
                if len(f)>30*f.samplerate:raise ValueError("En fazla 30 saniyelik bir dosya seç.")
                self.review(f.read(dtype='float32',always_2d=True).mean(axis=1),f.samplerate,'')
        except Exception as e:self.warn(e)
    def review(self,x,fs,t):
        from scipy.signal import resample_poly
        g=math.gcd(fs,RATE);x=resample_poly(x,RATE//g,fs//g)
        if len(x)<RATE*3 or not np.isfinite(x).all():raise ValueError("En az 3 saniyelik geçerli bir kayıt gerekli.")
        _,clip,_=prepare_ref(x)
        if clip>2:raise ValueError("Seste bozulma var. Mikrofondan biraz uzaklaşıp yeniden dene.")
        self.pending=x;self.wave.set(x);self.transcript.setText(t);self.draft.show()
        self.clock.setText(f"{len(x)/RATE:.1f} sn");self.hint.setText("Kaydı dinle ve okuduğun metni kontrol et.")
        self.controls()
    def discard(self):
        self.pending=None;self.draft.hide();self.wave.set(None);self.clock.setText('00:00')
        self.hint.setText('Sadece kendi sesini kaydet. Sessiz bir ortamda 8–12 saniye konuş.');self.controls()
    def accept(self):
        lang=['tr','en'][self.recLang.currentIndex()]
        try:
            st.action('/ref',dict(own_voice=True,lang=lang,text=self.transcript.text(),
                name=f"{lang.upper()} · {time.strftime('%H.%M.%S')}",pcm=base64.b64encode(pcm_bytes(self.pending)).decode()))
            self.discard();self.refresh();self.prompt();self.status.setText("Yeni kayıt profile eklendi.")
        except Exception as e:self.warn(e)
    def install(self):
        try:
            import setup_models
            setup_models.prepare(lambda s:self.installed.emit('~'+s))
            self.installed.emit('')
        except Exception as e:self.installed.emit('Model kurulamadı. İnterneti ve boş alanı kontrol edip tekrar dene. '+str(e)[:95])
    def after_install(self,msg):
        if msg.startswith('~'):self.status.setText(msg[1:]);return
        self.installing=False;self.ready=not msg;self.status.setText(msg or 'Model hazır.');self.controls()
    def start(self):
        if self.running:st.action('/cancel',{});self.status.setText('Durduruluyor…');return
        if not self.ready:
            self.installing=True;self.controls()
            threading.Thread(target=self.install,daemon=True).start();return
        try:
            value=self.duration.text().strip().replace(',','.')
            if value and not value.replace('.','',1).isdigit():raise ValueError('Süreyi saniye olarak yaz.')
            st.action('/generate',dict(text=self.text.toPlainText(),lang=['tr','en'][self.lang.currentIndex()],
                seconds=float(value) if value else None,level=self.level.value()/100,
                check=self.check.isChecked(),personal=self.personal.isChecked()))
            self.running=True;self.controls()
        except Exception as e:self.warn(e)
    def tick(self):
        if self.stream is not None:
            sec=int(time.monotonic()-self.began);self.clock.setText(f"00:{sec:02}")
            if self.frame:self.wave.set(np.concatenate(self.frame[-40:]))
            if sec>=30:self.finish_take()
        if self.running:
            with st.lock:j=st.job.copy()
            self.status.setText(j.get('error') or j.get('msg','İşleniyor'));self.progress.setValue(int(j.get('n',0)))
            if not j['active']:
                self.running=False;self.refresh()
                if j.get('result'):
                    self.wave.set(load_wav(st.made/(j['result']+'.wav')))
                    self.status.setText('Hazır  ·  '+self.results[0]['voice']+f"  ·  {self.results[0]['duration']} sn")
    def closeEvent(self,event):
        if self.running or self.installing:
            event.ignore();self.warn('Kapatmadan önce işlemin bitmesini bekle veya seslendirmeyi durdur.');return
        if self.stream is not None:self.stream.close()
        winsound.PlaySound(None,0);event.accept()
def main():
    app=QApplication(sys.argv);app.setStyle("Fusion");app.setStyleSheet(STYLE)
    window=Window();window.show()
    if '--self-test' in sys.argv:
        def check():
            import sounddevice,soundfile,setup_models
            assert len(PROMPTS['tr'])==len(PROMPTS['en'])==64
            path=Path(sys.argv[sys.argv.index('--self-test')+1])
            window.grab().save(str(path))
            if '--test-render' in sys.argv:
                window.lang.setCurrentIndex(1);window.example();window.start()
                def poll():
                    if window.running:QTimer.singleShot(500,poll);return
                    path.with_suffix('.txt').write_text(window.status.text(),encoding='utf8')
                    app.quit()
                poll()
            else:app.quit()
        QTimer.singleShot(450,check)
    return app.exec()
if __name__=='__main__':sys.exit(main())
