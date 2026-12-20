package studio.tini

import android.Manifest
import android.app.*
import android.content.*
import android.content.pm.PackageManager
import android.content.res.ColorStateList
import android.graphics.*
import android.graphics.drawable.GradientDrawable
import android.media.*
import android.os.Bundle
import android.text.InputType
import android.view.*
import android.widget.*
import org.json.JSONObject
import java.io.*
import java.net.*
import java.nio.*
import java.security.MessageDigest
import java.util.Locale
import kotlin.concurrent.thread
import kotlin.math.*

class MainActivity : Activity() {
    companion object { init { System.loadLibrary("tini") } }
    private external fun validate(path:String):String?
    private external fun generate(models:String,table:String,files:Array<String>,text:String,en:Boolean,
                                  level:Float,seconds:Float,dest:String):String?
    private val root by lazy { noBackupFilesDir }
    private val draft by lazy { File(cacheDir,"draft.wav") }
    private val latest by lazy { File(root,"Tini.wav") }
    private val prefs by lazy { getSharedPreferences("tini",MODE_PRIVATE) }
    private fun json(name:String)=assets.open(name).bufferedReader().use{JSONObject(it.readText())}
    private val prompts by lazy { json("prompts.json") }
    private val ink=Color.rgb(20,47,49)
    private val green=Color.rgb(0,111,92)
    private val mint=Color.rgb(171,244,213)
    private val paper=Color.rgb(241,244,239)
    private val white=Color.WHITE
    private val soft=Color.rgb(220,242,232)
    private val coral=Color.rgb(255,184,149)
    private val gray=Color.rgb(77,104,101)
    private fun dp(i:Int)=(resources.displayMetrics.density*i).roundToInt()
    private fun rounded(c:Int,r:Int=13)=GradientDrawable().apply{setColor(c);cornerRadius=dp(r).toFloat()}
    private fun layout(horizontal:Boolean=false)=LinearLayout(this).apply{
        orientation=if(horizontal) LinearLayout.HORIZONTAL else LinearLayout.VERTICAL
        gravity=Gravity.CENTER_VERTICAL
    }
    private fun LinearLayout.put(v:View,weight:Float=0f,space:Int=0){
        val horizontal=orientation==LinearLayout.HORIZONTAL
        val lp=LinearLayout.LayoutParams(if(horizontal) (if(weight>0f) 0 else -2) else -1,-2,weight)
        if(horizontal)lp.leftMargin=dp(space) else lp.topMargin=dp(space)
        addView(v,lp)
    }
    private fun label(t:String,sz:Int=15,c:Int=ink,bold:Boolean=false)=TextView(this).apply{
        text=t;textSize=sz.toFloat();setTextColor(c)
        if(bold)setTypeface(Typeface.DEFAULT,Typeface.BOLD)
        setLineSpacing(0f,1.12f)
    }
    private fun btn(t:String,bg:Int=soft,fg:Int=green,fn:()->Unit)=Button(this).apply{
        text=t;textSize=14f;isAllCaps=false;setTextColor(fg);typeface=Typeface.DEFAULT_BOLD
        setPadding(dp(7),dp(9),dp(7),dp(9));minWidth=0;minimumWidth=0;minimumHeight=dp(44);minHeight=dp(44)
        background=rounded(bg);setOnClickListener{fn()}
    }
    private fun card(c:Int)=layout().apply{background=rounded(c,22);setPadding(dp(17),dp(17),dp(17),dp(17))}
    private fun bar()=ProgressBar(this,null,android.R.attr.progressBarStyleHorizontal).apply{
        max=100;progressTintList=ColorStateList.valueOf(green)
    }
    private fun input(h:String)=EditText(this).apply{
        hint=h;textSize=16f;setTextColor(ink);setHintTextColor(gray);background=rounded(paper)
        setPadding(dp(12),dp(12),dp(12),dp(12))
    }
    private val status by lazy{label("Yalnızca kendi sesini kaydet.",14,green,true)}
    private val prompt by lazy{label("",19,white,true)}
    private val tag by lazy{label("",13,mint,true)}
    private val tally by lazy{label("",16,mint,true)}
    private val rail by lazy{bar().apply{progressTintList=ColorStateList.valueOf(mint)}}
    private val actions by lazy{layout(true)}
    private val history by lazy{layout()}
    private val output by lazy{layout(true)}
    private val langs by lazy{layout(true)}
    private val goals by lazy{layout(true)}
    private val textBox by lazy{input("Okunacak metni yaz…").apply{minLines=4;maxLines=10;gravity=Gravity.TOP}}
    private val duration by lazy{input("Otomatik").apply{inputType=InputType.TYPE_CLASS_NUMBER or InputType.TYPE_NUMBER_FLAG_DECIMAL}}
    private val emphasis by lazy{SeekBar(this).apply{max=65;progress=25;progressTintList=ColorStateList.valueOf(green);thumbTintList=ColorStateList.valueOf(green)}}
    private val action by lazy{btn("Sesimle oku",green,white){if(busy){cancel=true;status.text="Durduruluyor…"}else synth()}}
    private val workBar by lazy{bar()}

    private var language="tr"
    private var idx=0
    private var goal=8
    private var player:MediaPlayer?=null
    private var pending=false
    @Volatile private var recording=false
    @Volatile private var capturing=false
    @Volatile private var cancel=false
    @Volatile private var busy=false
    private fun takes()=root.listFiles()?.filter{it.name.startsWith("take-")&&it.extension=="wav"}?.sortedBy{it.name}?:emptyList()
    private fun notifyUser(t:String){status.text=t;Toast.makeText(this,t,Toast.LENGTH_LONG).show()}
    private fun onMain(f:()->Unit)=runOnUiThread {if(!isDestroyed && !isFinishing)f()}
    private fun message(t:String)=onMain {status.text=t}
    private fun ready()=!busy && !capturing && !pending
    override fun onCreate(state:Bundle?){
        super.onCreate(state)
        window.statusBarColor=paper;window.navigationBarColor=paper
        window.decorView.systemUiVisibility=View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR or View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR
        goal=prefs.getInt("goal",8);language=prefs.getString("lang","tr")?:"tr"
        idx=prefs.getInt("idx",takes().size%64)
        draft.delete()
        val scroll=ScrollView(this)
        scroll.setOnApplyWindowInsetsListener {v,i->
            v.setPadding(0,i.systemWindowInsetTop,0,i.systemWindowInsetBottom);i
        }
        val body=layout().apply{setPadding(dp(16),dp(12),dp(16),dp(24))}
        scroll.addView(body);scroll.setBackgroundColor(paper);setContentView(scroll)
        body.put(layout(true).apply{
            put(ImageView(context).apply{setImageResource(studio.tini.R.drawable.icon);adjustViewBounds=true;maxWidth=dp(40);maxHeight=dp(40)})
            put(label("Tını",32,ink,true),1f,10);put(label("●  Cihazda",14,green,true))
        })
        body.put(langs,space=14)
        body.put(card(ink).apply{
            put(layout(true).apply{put(label("Ses profilim",22,white,true),1f);put(tally)})
            put(goals,space=12);put(rail,space=8)
            put(layout(true).apply{
                put(this@MainActivity.tag,1f)
                put(btn("  ‹  ",gray,white){if(ready()){idx=(idx+63)%64;refresh()}})
                put(btn("  ›  ",gray,white){if(ready()){idx=(idx+1)%64;refresh()}},space=7)
            },space=8)
            put(prompt,space=10);put(actions,space=16)
        },space=14)
        body.put(status,space=12)
        body.put(card(white).apply{
            put(label("Metni seslendir",22,ink,true));put(textBox,space=12)
            put(layout(true).apply{
                put(label("Süre (sn)"),1f);put(duration,1.3f,6)
            },space=10)
            put(layout(true).apply{put(label("Vurgu"));put(emphasis,1f,10)},space=10)
            put(label("Tüm kayıtlar kullanılır. İlk okumada yaklaşık 1,5 GB model indirilir. Wi-Fi önerilir.",13,gray),space=12)
            put(workBar,space=10);put(action,space=8);put(output,space=10)
        },space=14)
        body.put(history,space=14)
        textBox.setText(state?.getString("text")?:"");duration.setText(state?.getString("seconds")?:"")
        refresh()
    }
    override fun onSaveInstanceState(out:Bundle){
        out.putString("text",textBox.text.toString());out.putString("seconds",duration.text.toString());super.onSaveInstanceState(out)
    }
    private fun refresh(){
        val files=takes()
        prefs.edit().putInt("goal",goal).putInt("idx",idx).putString("lang",language).apply()
        langs.removeAllViews()
        listOf("tr" to "Türkçe","en" to "English").forEachIndexed{i,(key,name)->
            langs.put(btn(name,if(key==language)green else white,if(key==language)white else ink){
                if(ready()){language=key;refresh()}
            },1f,i*7)
        }
        goals.removeAllViews()
        listOf(8,16,32,64).forEachIndexed{i,n->
            goals.put(btn("$n",if(goal==n)mint else gray,if(goal==n)ink else white){goal=n;refresh()},1f,if(i>0)6 else 0)
        }
        tally.text="${files.size} / $goal";rail.progress=min(100,files.size*100/goal)
        tag.text="OKUMA   ${idx+1} / 64"
        prompt.text=prompts.getJSONArray(language).getString(idx)
        actions.removeAllViews()
        when {
            pending->{
                actions.put(btn("Dinle"){play(draft)},1f)
                actions.put(btn("Sil",coral,ink){finishDraft(false)},.65f,6)
                actions.put(btn("Sesim · Ekle",mint,ink){finishDraft(true)},1.5f,6)
            }
            capturing->actions.put(btn("■   Durdur",coral,ink){recording=false},1f)
            else->actions.put(btn(if(files.size>=64)"64 kayıt tamam" else "●   Kayda başla",mint,ink){
                if(ready() && files.size<64)requestMic()
            },1f)
        }
        action.text=if(busy)"Durdur" else "Sesimle oku"
        action.isEnabled=!capturing && !pending
        listOf(textBox,duration,emphasis).forEach{it.isEnabled=!busy}
        output.removeAllViews()
        if(latest.exists() && !busy){
            output.put(btn("Son sesi dinle"){if(ready())play(latest)},1f)
            output.put(btn("WAV kaydet"){if(ready())startActivityForResult(Intent(Intent.ACTION_CREATE_DOCUMENT).apply{
                addCategory(Intent.CATEGORY_OPENABLE);type="audio/wav";putExtra(Intent.EXTRA_TITLE,"Tini.wav")
            },8)},1f,8)
        }
        history.removeAllViews()
        history.put(label("Kayıtlarım · ${files.size}",18,ink,true))
        files.forEachIndexed{i,file->
            history.put(layout(true).apply{
                put(label("Kayıt ${i+1}  ·  ${(file.length()-44)/48000} sn"),1f)
                put(btn("Dinle",white,green){if(ready())play(file)})
                put(btn("Sil",white,Color.rgb(157,57,35)){if(ready())AlertDialog.Builder(this@MainActivity)
                    .setMessage("Bu kayıt silinsin mi?").setNegativeButton("Vazgeç",null)
                    .setPositiveButton("Sil"){_,_->stopPlay();file.delete();refresh()}.show()},space=6)
            },space=7)
        }
    }
    private fun finishDraft(keep:Boolean){
        stopPlay()
        if(keep){
            if(!draft.renameTo(File(root,"take-"+System.currentTimeMillis()+".wav"))){notifyUser("Kaydedilemedi.");return}
            idx=(idx+1)%64;status.text="Ses profiline eklendi."
        }else{draft.delete();status.text="Kayıt silindi."}
        pending=false;refresh()
    }
    private fun stopPlay(){player?.release();player=null}
    private fun play(file:File){
        stopPlay()
        try{player=MediaPlayer().apply{setDataSource(file.absolutePath);prepare();start()}}
        catch(e:Exception){notifyUser("Ses açılamadı.")}
    }
    private fun requestMic(){
        if(checkSelfPermission(Manifest.permission.RECORD_AUDIO)!=PackageManager.PERMISSION_GRANTED){
            requestPermissions(arrayOf(Manifest.permission.RECORD_AUDIO),4)
        }else capture()
    }
    override fun onRequestPermissionsResult(code:Int,permissions:Array<out String>,grants:IntArray){
        super.onRequestPermissionsResult(code,permissions,grants)
        if(code==4 && grants.firstOrNull()==PackageManager.PERMISSION_GRANTED && ready())capture()
        else notifyUser("Kayıt için mikrofon izni gerekiyor.")
    }
    private fun capture(){
        stopPlay();capturing=true;recording=true;refresh();status.text="Kaydediliyor…"
        thread{
            var recorder:AudioRecord?=null
            try{
                val channel=AudioFormat.CHANNEL_IN_MONO;val format=AudioFormat.ENCODING_PCM_16BIT
                val rate=48000
                val r=AudioRecord(MediaRecorder.AudioSource.MIC,rate,channel,format,max(16384,AudioRecord.getMinBufferSize(rate,channel,format)))
                recorder=r;r.startRecording()
                check(r.recordingState==AudioRecord.RECORDSTATE_RECORDING){"Mikrofon kullanılamıyor."}
                val x=ShortArray(rate*30);var n=0
                while(recording && n<x.size){
                    val m=r.read(x,n,min(4800,x.size-n))
                    check(m>0){"Mikrofon kesildi."};n+=m
                    if(n%rate<4800)message("Kaydediliyor · "+n/rate+" sn")
                }
                r.stop();r.release();recorder=null
                val bytes=(n/2)*2
                val buf=ByteBuffer.allocate(44+bytes).order(ByteOrder.LITTLE_ENDIAN)
                buf.put("RIFF".toByteArray()).putInt(36+bytes).put("WAVEfmt ".toByteArray()).putInt(16)
                buf.putShort(1).putShort(1).putInt(24000).putInt(48000).putShort(2).putShort(16)
                buf.put("data".toByteArray()).putInt(bytes)
                // Low-pass filter before downsampling the microphone from 48 to 24 kHz.
                val fir=DoubleArray(31){k->val j=k-15
                    (if(j==0).45 else sin(.45*PI*j)/(PI*j))*(.5-.5*cos(2*PI*k/30))
                }
                for(i in 0 until bytes step 2){
                    var v=0.0
                    for(j in fir.indices)v+=fir[j]*x[(i+j-15).coerceIn(0,n-1)]
                    buf.putShort(v.roundToInt().coerceIn(-32768,32767).toShort())
                }
                draft.writeBytes(buf.array());validate(draft.path)?.let{throw IOException(it)}
                onMain{pending=true;status.text="Dinle ve yalnızca ses sana aitse ekle."}
            }catch(e:Exception){draft.delete();message(e.message?:"Kayıt kesildi.")}
            finally{recorder?.release();onMain{capturing=false;recording=false;refresh()}}
        }
    }
    override fun onActivityResult(code:Int,res:Int,data:Intent?){
        super.onActivityResult(code,res,data)
        if(code==8 && res==RESULT_OK)data?.data?.let{uri->
            try{
                val stream=contentResolver.openOutputStream(uri)?:throw IOException()
                stream.use{out->latest.inputStream().use{it.copyTo(out)}}
                notifyUser("WAV kaydedildi.")
            }catch(e:Exception){notifyUser("Dosya kaydedilemedi.")}
        }
    }
    private fun modelFiles(){
        val manifest=json("weights.json")
        val keys=manifest.keys().asSequence().sorted().toList()
        val block=ByteArray(256*1024)
        keys.forEachIndexed{i,key->
            val item=manifest.getJSONObject(key);val url=item.getString("url")
            val file=File(root,key);val size=item.getLong("bytes")
            val part=File(root,"$key.part")
            val label="Model · "+(i+1)+"/"+keys.size
            message("$label denetleniyor")
            fun transfer(input:InputStream,out:OutputStream?):Boolean{
                val h=MessageDigest.getInstance("SHA-256")
                var n=0L;var last=0L
                while(true){
                    if(cancel)throw InterruptedIOException()
                    val k=input.read(block);if(k<0)break
                    n+=k;require(n<=size)
                    out?.write(block,0,k);h.update(block,0,k)
                    if(out!=null && n-last>3000000){message("$label  ·  "+n/1000000+" / "+size/1000000+" MB");last=n}
                }
                val hex=h.digest().joinToString(""){"%02x".format(Locale.US,it.toInt() and 255)}
                return n==size && hex==item.getString("sha256")
            }
            if(file.exists() && file.length()==size && file.inputStream().use{transfer(it,null)})return@forEachIndexed
            val conn=URL(url).openConnection() as HttpURLConnection
            try{
                conn.connectTimeout=30000;conn.readTimeout=100000;conn.setRequestProperty("Accept-Encoding","identity")
                check(conn.responseCode==200 && conn.url.protocol=="https"){"Model indirilemedi. İnterneti kontrol et."}
                val ok=conn.inputStream.use{src->part.outputStream().use{out->transfer(src,out)}}
                check(ok && part.renameTo(file)){"Model doğrulanamadı veya depolama dolu."}
            }finally{conn.disconnect();part.delete()}
        }
    }
    fun progress(value:Int):Boolean{
        onMain{
            workBar.progress=max(value,workBar.progress)
            status.text=(if(value<26)"Profil hazırlanıyor" else "Seslendiriliyor")+" · %"+workBar.progress
        }
        return !cancel
    }
    private fun synth(){
        if(!ready())return
        val files=takes().map{it.path}.toTypedArray()
        if(files.isEmpty()){notifyUser("Önce kendi sesini kaydet.");return}
        val phrase=textBox.text.toString().trim().lowercase(Locale.forLanguageTag(language))
        if(phrase.length !in 1..1500){notifyUser("1–1500 karakter gir.");return}
        val d=duration.text.toString().trim().replace(',','.')
        val seconds=if(d.isEmpty())0f else d.toFloatOrNull()?:-1f
        if(d.isNotEmpty() && seconds !in .5f..600f){notifyUser("Süre 0,5–600 saniye olmalı.");return}
        val level=(20+emphasis.progress)/100f;val en=language=="en"
        stopPlay();busy=true;cancel=false;workBar.progress=0;refresh()
        window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        val temp=File(root,"render.tmp")
        thread{
            try{
                modelFiles()
                val tok=File(root,"tokens.tsv")
                assets.open("tokens.tsv").use{input->tok.outputStream().use{input.copyTo(it)}}
                if(cancel)throw InterruptedIOException()
                val err=generate(root.path,tok.path,files,phrase,en,level,seconds,temp.path)
                check(err==null){err?:"Okuma tamamlanamadı."}
                if(cancel)throw InterruptedIOException()
                check(temp.renameTo(latest)){"WAV kaydedilemedi."}
                onMain{workBar.progress=100;notifyUser("Ses hazır. Yeni okumadan önce WAV kaydet ile saklayabilirsin.")}
            }catch(e:Exception){onMain{notifyUser(if(cancel)"Durduruldu." else e.message?:"İşlem tamamlanamadı.")}}
            finally{
                temp.delete()
                onMain{busy=false;window.clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);refresh()}
            }
        }
    }
    override fun onStop(){recording=false;stopPlay();super.onStop()}
    override fun onDestroy(){cancel=true;recording=false;stopPlay();super.onDestroy()}
}
