import SwiftUI
import AVFoundation
import CryptoKit

private let ink = Color(red:0.08,green:0.18,blue:0.19)
private let teal = Color(red:0.0,green:0.42,blue:0.38)
private let mint = Color(red:0.66,green:0.94,blue:0.82)
private let paper = Color(red:0.95,green:0.96,blue:0.94)
private let fm = FileManager.default
private let assets = Bundle.main.resourceURL!.appendingPathComponent("Assets")
private struct Weight: Decodable { let bytes: Int64; let sha256: String; let url: URL }
private func readAsset<T: Decodable>(_ name:String) throws -> T {
    try JSONDecoder().decode(T.self,from:Data(contentsOf: assets.appendingPathComponent(name)))
}
private struct Failure: LocalizedError {
    var message:String
    init(_ s:String){message=s}
    var errorDescription:String? {message}
}
private func verified(_ url:URL,_ item:Weight) throws -> Bool {
    guard let f=try? FileHandle(forReadingFrom:url) else {return false}
    defer {try? f.close()}
    guard try f.seekToEnd() == UInt64(item.bytes) else {return false}
    try f.seek(toOffset:0)
    var hash=SHA256()
    while let chunk=try f.read(upToCount:1048576), !chunk.isEmpty {
        try Task.checkCancellation()
        hash.update(data:chunk)
    }
    return hash.finalize().map{String(format:"%02x",$0)}.joined() == item.sha256
}
private func weights(_ root:URL,_ status:@escaping (String)->Void) async throws {
    let manifest:[String:Weight]=try readAsset("weights.json")
    for (i,key) in manifest.keys.sorted().enumerated() {
        let url=root.appendingPathComponent(key), w=manifest[key]!
        status("Model denetleniyor · \(i+1)/\(manifest.count)")
        if try verified(url,w){continue}
        status("Model indiriliyor · \(i+1)/\(manifest.count) · \(w.bytes/1000000) MB")
        let (file,response)=try await URLSession.shared.download(from:w.url)
        defer {try? fm.removeItem(at:file)}
        guard let http=response as? HTTPURLResponse,http.statusCode==200,
              response.url?.scheme=="https",try verified(file,w) else {throw Failure("Model doğrulanamadı. Bağlantıyı kontrol et.")}
        try? fm.removeItem(at:url)
        try fm.moveItem(at:file,to:url)
    }
}
private final class StopFlag: @unchecked Sendable {
    private let lock=NSLock()
    private var stop=false
    func cancel(){lock.lock();stop=true;lock.unlock()}
    var active:Bool {lock.lock();defer{lock.unlock()};return !stop}
}
@MainActor
private final class Studio: NSObject, ObservableObject, AVAudioRecorderDelegate {
    @Published var takes:[URL]=[]
    @Published var status="Yalnızca kendi sesini kaydet."
    @Published var draft:URL?
    @Published var result:URL?
    @Published var busy=false
    @Published var recording=false
    @Published var seconds=0
    @Published var percent=0
    @Published var english=false
    @Published var index=0
    @Published var level=0.45
    @Published var text=""
    @Published var target=""
    private let root=fm.urls(for:.applicationSupportDirectory,in:.userDomainMask)[0].appendingPathComponent("Tini",isDirectory:true)
    private var mic:AVAudioRecorder?
    private var player:AVAudioPlayer?
    private var timer:Timer?
    private var job:Task<Void,Never>?
    private var flag=StopFlag()
    private var prompts:[String:[String]]=[:]
    var prompt:String {prompts[english ? "en":"tr"]?[index] ?? ""}
    var output:URL {root.appendingPathComponent("Tini.wav")}
    override init(){
        super.init()
        do {
            var dir=root
            try fm.createDirectory(at:dir,withIntermediateDirectories:true)
            var v=URLResourceValues();v.isExcludedFromBackup=true;try dir.setResourceValues(v)
            prompts=try readAsset("prompts.json")
            takes=try fm.contentsOfDirectory(at:dir,includingPropertiesForKeys:nil)
                .filter{$0.lastPathComponent.hasPrefix("take-") && $0.pathExtension=="wav"}
                .sorted{$0.lastPathComponent<$1.lastPathComponent}
            index=takes.count%64
            if fm.fileExists(atPath:output.path){result=output}
        }catch{status=error.localizedDescription}
    }
    func play(_ file:URL){
        do {
            player?.stop()
            let session=AVAudioSession.sharedInstance()
            try session.setCategory(.playback)
            try session.setActive(true)
            player=try AVAudioPlayer(contentsOf:file)
            if player?.play() != true {throw Failure("Ses açılamadı.")}
        }catch{status=error.localizedDescription}
    }
    func start(){
        guard !busy,!recording,takes.count<64 else{return}
        if let r=mic,r.isRecording{return}
        AVAudioSession.sharedInstance().requestRecordPermission { ok in
            Task { @MainActor in
                guard ok else {self.status="Ayarlar bölümünde mikrofon izni ver.";return}
                self.beginRecording()
            }
        }
    }
    private func beginRecording(){
        guard !busy,!recording,draft==nil else{return}
        do{
            player?.stop()
            let session=AVAudioSession.sharedInstance()
            try session.setCategory(.playAndRecord,mode:.measurement,options:[.defaultToSpeaker])
            try session.setActive(true)
            let tmp=fm.temporaryDirectory.appendingPathComponent("sample.wav")
            try? fm.removeItem(at:tmp)
            let r=try AVAudioRecorder(url:tmp,settings:[
                AVFormatIDKey:Int(kAudioFormatLinearPCM),AVSampleRateKey:24000.0,AVNumberOfChannelsKey:1,
                AVLinearPCMBitDepthKey:16,AVLinearPCMIsFloatKey:false,AVLinearPCMIsBigEndianKey:false])
            r.delegate=self
            guard r.record(forDuration:29.9) else{throw Failure("Mikrofon başlatılamadı.")}
            mic=r;recording=true;seconds=0;status="Kaydediliyor · 0 sn"
            timer=Timer.scheduledTimer(withTimeInterval:1,repeats:true){_ in
                Task { @MainActor in
                    guard self.recording else{return}
                    self.seconds+=1;self.status="Kaydediliyor · \(self.seconds) sn"
                }
            }
        }catch{status=error.localizedDescription}
    }
    func stop(){mic?.stop()}
    nonisolated func audioRecorderDidFinishRecording(_ recorder:AVAudioRecorder,successfully flag:Bool){
        let url=recorder.url
        Task { @MainActor in
            self.timer?.invalidate();self.recording=false;self.mic=nil
            try? AVAudioSession.sharedInstance().setActive(false)
            if let issue=TiniCheck(url.path) {
                self.status=issue;try? fm.removeItem(at:url)
            }else if flag{
                self.draft=url;self.status="Dinle ve sana aitse profile ekle."
            }else{self.status="Kayıt kesildi. Tekrar dene."}
        }
    }
    func accept(_ save:Bool){
        guard let d=draft else{return}
        player?.stop()
        do {
            if save {
                let file=root.appendingPathComponent("take-\(Date().timeIntervalSince1970).wav")
                try fm.moveItem(at:d,to:file);takes.append(file)
                index=(index+1)%64;status="Ses profiline eklendi."
            }else{try fm.removeItem(at:d);status="Kayıt silindi."}
            draft=nil
        }catch{status=error.localizedDescription}
    }
    func remove(_ file:URL){
        guard !busy,!recording else{return}
        player?.stop()
        do{try fm.removeItem(at:file);takes.removeAll{$0==file};status="Kayıt silindi."}
        catch{status=error.localizedDescription}
    }
    func cancel(){flag.cancel();job?.cancel();status="Durduruluyor…"}
    func render(){
        let t=text.trimmingCharacters(in:.whitespacesAndNewlines).lowercased(with:Locale(identifier:english ? "en_US":"tr_TR"))
        guard !busy,!recording,!takes.isEmpty,!t.isEmpty,t.count<=1500 else{status="1–1500 karakter gir ve bir kayıt ekle.";return}
        let d=target.isEmpty ? Float(0) : Float(target.replacingOccurrences(of:",",with:".")) ?? -1
        guard target.isEmpty || (0.5...600).contains(d) else{status="Süre 0,5–600 saniye olmalı.";return}
        let paths=takes.map{$0.path},en=english,l=Float(level),dir=root
        let file=root.appendingPathComponent("render.tmp")
        let token=StopFlag();flag=token
        player?.stop();busy=true;percent=0;status="Hazırlanıyor…"
        UIApplication.shared.isIdleTimerDisabled=true
        let message:(String)->Void={s in DispatchQueue.main.async {self.status=s}}
        job=Task {
            defer{busy=false;UIApplication.shared.isIdleTimerDisabled=false;job=nil;try? fm.removeItem(at:file)}
            do {
                try await weights(dir,message)
                try Task.checkCancellation()
                let error=await Task.detached(priority:.userInitiated){
                    TiniSpeak(dir.path,assets.appendingPathComponent("tokens.tsv").path,paths,t,en,l,d,file.path){p in
                        DispatchQueue.main.async {
                            self.percent=max(self.percent,Int(p))
                            self.status=(p<26 ? "Profil hazırlanıyor" : "Seslendiriliyor")+" · %\(self.percent)"
                        }
                        return token.active
                    }
                }.value
                try Task.checkCancellation()
                if let e=error{throw Failure(e)}
                if fm.fileExists(atPath:output.path){_ = try fm.replaceItemAt(output,withItemAt:file)}
                else {try fm.moveItem(at:file,to:output)}
                result=output;status="Sesin hazır. Yeni okumadan önce paylaşarak saklayabilirsin."
            }catch{status=token.active ? error.localizedDescription:"Durduruldu."}
        }
    }
}
private extension View {
    func panel(_ bg:Color = .white)->some View {
        padding(18).frame(maxWidth:.infinity,alignment:.leading).background(bg,in:RoundedRectangle(cornerRadius:22))
    }
}
private struct StudioView: View {
    @StateObject private var s=Studio()
    @AppStorage("goal") var goal=8
    @State private var pending:URL?
    @Environment(\.scenePhase) var phase
    var body: some View {
        ScrollView {
            VStack(alignment:.leading,spacing:16) {
                HStack {
                    Image(systemName:"waveform").font(.title.bold()).foregroundStyle(teal)
                    Text("Tını").font(.largeTitle.bold())
                    Spacer()
                    Label("Cihazda",systemImage:"lock.fill").font(.caption.bold()).foregroundStyle(teal)
                }
                Picker("Dil",selection:$s.english){Text("Türkçe").tag(false);Text("English").tag(true)}
                    .pickerStyle(.segmented).disabled(s.busy || s.recording || s.draft != nil)
                VStack(alignment:.leading,spacing:14) {
                    HStack{Text("Ses profilim").font(.title2.bold());Spacer();Text("\(s.takes.count) / \(goal)").bold().foregroundStyle(mint)}
                    HStack{ForEach([8,16,32,64],id:\.self){n in
                        Button("\(n)"){goal=n}.frame(maxWidth:.infinity).padding(9).background(goal==n ? mint : .white.opacity(0.12),in:Capsule()).foregroundStyle(goal==n ? ink:Color.white)
                    }}
                    ProgressView(value:min(1,Double(s.takes.count)/Double(goal))).tint(mint)
                    HStack {
                        Text("OKUMA  \(s.index+1) / 64").font(.caption.bold())
                        Spacer()
                        Button{ s.index=(s.index+63)%64 }label:{Image(systemName:"chevron.left").padding(6)}
                        Button{ s.index=(s.index+1)%64 }label:{Image(systemName:"chevron.right").padding(6)}
                    }.disabled(s.recording || s.draft != nil)
                    Text(s.prompt).font(.title3.weight(.medium)).fixedSize(horizontal:false,vertical:true)
                    if let file=s.draft {
                        HStack{Button("Dinle"){s.play(file)};Spacer();Button("Sil"){s.accept(false)}}
                        Button("Ses bana ait · Profile ekle"){s.accept(true)}.buttonStyle(.borderedProminent).tint(mint).foregroundStyle(ink)
                    }else{
                        Button{if s.recording{s.stop()}else{s.start()}}label:{
                            Label(s.recording ? "Durdur · \(s.seconds) sn":"Kayda başla",systemImage:s.recording ? "stop.fill":"mic.fill").frame(maxWidth:.infinity).padding(6)
                        }.buttonStyle(.borderedProminent).tint(s.recording ? Color.orange:mint).foregroundStyle(ink).disabled(s.busy || s.takes.count>=64)
                    }
                }.foregroundStyle(.white).tint(mint).panel(ink)
                Text(s.status).font(.subheadline.weight(.medium)).foregroundStyle(teal)
                VStack(alignment:.leading,spacing:14){
                    Text("Metni seslendir").font(.title2.bold())
                    TextField("Okunacak metni yaz…",text:$s.text,axis:.vertical).lineLimit(4...12).padding().background(paper,in:RoundedRectangle(cornerRadius:12))
                    HStack {Text("Süre (sn)");Spacer();TextField("Otomatik",text:$s.target).multilineTextAlignment(.trailing).keyboardType(.decimalPad)}
                    HStack{Text("Vurgu");Slider(value:$s.level,in:0.2...0.85);Text("\(Int(round(s.level*100)))")}
                    Text("Tüm kayıtlar kullanılır. İlk işlemde yaklaşık 1,5 GB model indirilir. Wi-Fi önerilir.").font(.caption).foregroundStyle(.secondary)
                    if s.busy{ProgressView(value:Double(s.percent),total:100)}
                    Button{if s.busy{s.cancel()}else{s.render()}}label:{Text(s.busy ? "Durdur":"Sesimle oku").bold().frame(maxWidth:.infinity).padding(6)}
                        .buttonStyle(.borderedProminent).disabled(s.recording || s.draft != nil || s.takes.isEmpty)
                    if let file=s.result,!s.busy{
                        HStack{Button("Son sesi dinle"){s.play(file)};Spacer();ShareLink(item:file){Label("WAV",systemImage:"square.and.arrow.up")}}.disabled(s.recording)
                    }
                }.panel()
                DisclosureGroup("Kayıtlarım · \(s.takes.count)") {
                    ForEach(Array(s.takes.enumerated()),id:\.offset){i,file in
                        HStack{Button("Kayıt \(i+1) · Dinle"){s.play(file)};Spacer();Button("Sil",role:.destructive){pending=file}}.padding(.vertical,8)
                    }
                }.disabled(s.busy || s.recording).panel()
            }.padding()
        }.background(paper).tint(teal).foregroundStyle(ink).preferredColorScheme(.light).scrollDismissesKeyboard(.interactively)
        .onChange(of:phase){p in if p != .active && s.recording{s.stop()}}
        .alert("Bu kayıt silinsin mi?",isPresented:Binding(get:{pending != nil},set:{if !$0{pending=nil}}),presenting:pending){file in
            Button("Sil",role:.destructive){s.remove(file)};Button("Vazgeç",role:.cancel){}
        }
    }
}
@main struct TiniApp: App {var body:some Scene {WindowGroup{StudioView()}}}
