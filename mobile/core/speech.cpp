#include "speech.h"
#ifdef _WIN32
#define NOMINMAX
#include <windows.h>
#define ORT_API_MANUAL_INIT
#endif
#include <onnxruntime_cxx_api.h>
#include <algorithm>
#include <cmath>
#include <cstring>
#include <fstream>
#include <sstream>
#include <numeric>
#include <unordered_map>
#include <stdexcept>
using namespace std;
namespace tini {
using I=int64_t;
using F=vector<float>;
using Ids=vector<I>;
using Values=vector<Ort::Value>;
static void check(bool ok, const string &msg) { if(!ok) throw runtime_error(msg); }
static F audio(const string &path) {
    ifstream file(path,ios::binary);
    char head[12]; file.read(head,12);
    check(file && !memcmp(head,"RIFF",4) && !memcmp(head+8,"WAVE",4),"WAV dosyası okunamadı.");
    bool pcm=false;
    char tag[4]; uint32_t size;
    while(file.read(tag,4) && file.read((char*)&size,4)) {
        if(!memcmp(tag,"fmt ",4) && size>=16) {
            uint16_t f[8]; file.read((char*)f,16);
            pcm=file && (f[0]==1 || f[0]==65534) && f[1]==1 && f[2]==24000 && f[3]==0 && f[7]==16;
            size-=16;
        } else if(!memcmp(tag,"data",4)) {
            check(pcm && size>=144000 && size<=1440000 && size%2==0,"3–30 saniyelik 24 kHz mono kayıt gerekli.");
            vector<int16_t> samples(size/2);
            file.read((char*)samples.data(),size);
            check(bool(file),"Eksik kayıt.");
            float mean=accumulate(samples.begin(),samples.end(),0.)/samples.size();
            F x; float peak=0; int clip=0;
            for(auto s:samples){
                x.push_back((s-mean)/32768.f); peak=max(peak,abs(x.back())); clip+=abs(int(s))>=32500;
            }
            check(clip<x.size()/50,"Mikrofon çok yakın. Biraz uzaklaşıp tekrar dene.");
            F rms;
            for(size_t j=0;j+480<=x.size();j+=480)
                rms.push_back(sqrt(inner_product(x.begin()+j,x.begin()+j+480,x.begin()+j,0.f)/480));
            auto sorted=rms; sort(sorted.begin(),sorted.end());
            float gate=max(.003f,.12f*sorted[size_t(.98*sorted.size())]);
            int a=int(rms.size()),b=0,n=0;
            for(int j=0;j<int(rms.size());++j) if(rms[j]>gate){ a=min(a,j); b=j; n++; }
            a=max(0,a-8)*480; b=min(int(x.size()),(b+10)*480);
            check(peak>.009f && n>=65 && b-a>=72000,"Ses kısa veya çok düşük. En az beş saniye konuş.");
            F clean(x.begin()+a,x.begin()+b);
            for(auto &v:clean) v*=.85f/peak;
            return clean;
        }
        file.seekg(int64_t(size)+(size%2),ios::cur);
    }
    throw runtime_error("Ses verisi bulunamadı.");
}
void validate(const string &path){audio(path);}
struct Tokenizer {
    unordered_map<string,int> vocab,rank;
    explicit Tokenizer(const string &path) {
        ifstream input(path); string s;
        while(getline(input,s)){
            auto i=s.find('\t'); if(i==string::npos)continue;
            if(s[0]=='m')rank[s.substr(i+1)]=stoi(s.substr(1,i-1));
            else vocab[s.substr(i+1)]=stoi(s.substr(0,i));
        }
        check(vocab.size()>200,"Sözlük eksik.");
    }
    Ids encode(const string &line,bool english){
        Ids ids={6563,255,english?708:712};
        vector<string> word;
        auto flush=[&]{
            while(word.size()>1){
                int best=100000,index=-1;
                for(int i=1;i<int(word.size());i++){
                    auto r=rank.find(word[i-1]+" "+word[i]);
                    if(r!=rank.end() && r->second<best){best=r->second;index=i;}
                }
                if(index<0)break;
                word[index-1]+=word[index];word.erase(word.begin()+index);
            }
            for(auto &v:word){
                check(vocab.count(v)>0,"Rakamları yazıyla yaz ve özel simgeleri kaldır.");
                ids.push_back(vocab.at(v));
            }
            word.clear();
        };
        for(size_t i=0;i<line.size();){
            size_t j=i+1;
            while(j<line.size() && (line[j]&192)==128)++j;
            string c=line.substr(i,j-i);i=j;
            if(c==" "){flush();ids.push_back(2);}
            else if(string("!'(),-./:;?").find(c)!=string::npos){flush();word.push_back(c);flush();}
            else word.push_back(c);
        }
        flush();ids.insert(ids.end(),{0,6561,6561});return ids;
    }
};
static vector<string> split(string text){
    for(auto pair:vector<pair<string,string>>{{"’","'"},{"–",","},{"—",","},{"…","."},{"\"",""},{"“",""},{"”",""}}){
        size_t i;
        while((i=text.find(pair.first))!=string::npos)text.replace(i,pair.first.size(),pair.second);
    }
    istringstream in(text);string s,w;vector<string> lines;
    while(in>>w){
        check(w.size()<86,"Uzun sözcüğü kısalt.");
        if(!s.empty() && s.size()+w.size()>86){lines.push_back(s+",");s.clear();}
        if(!s.empty())s+=" ";
        s+=w;
        if(string(".!?").find(s.back())!=string::npos){lines.push_back(s);s.clear();}
    }
    if(!s.empty())lines.push_back(s+".");
    check(!lines.empty() && text.size()<=2200,"Daha kısa bir metin gir.");
    return lines;
}
struct Net {
    Ort::Session session{nullptr};
    vector<string> names;
    vector<const char*> in,out;
    Net(Ort::Env &env,string path){
        Ort::SessionOptions opts;
        opts.SetIntraOpNumThreads(3).SetInterOpNumThreads(1).DisableCpuMemArena();
        opts.SetGraphOptimizationLevel(GraphOptimizationLevel::ORT_ENABLE_ALL);
        opts.AddConfigEntry("session.intra_op.allow_spinning","0");
#ifdef _WIN32
        session=Ort::Session(env,wstring(path.begin(),path.end()).c_str(),opts);
#else
        session=Ort::Session(env,path.c_str(),opts);
#endif
        Ort::AllocatorWithDefaultOptions alloc;
        for(size_t i=0;i<session.GetInputCount();++i)names.emplace_back(session.GetInputNameAllocated(i,alloc).get());
        for(size_t i=0;i<session.GetOutputCount();++i)names.emplace_back(session.GetOutputNameAllocated(i,alloc).get());
        for(size_t i=0;i<names.size();++i)(i<session.GetInputCount()?in:out).push_back(names[i].c_str());
    }
    Values run(Values &args){
        check(args.size()==in.size(),"Model sürümü eşleşmiyor.");
        return session.Run(Ort::RunOptions{nullptr},in.data(),args.data(),args.size(),out.data(),out.size());
    }
};
template<class T> static Ort::Value tensor(T* data, Ids shape){
    static auto mem=Ort::MemoryInfo::CreateCpu(OrtArenaAllocator,OrtMemTypeDefault);
    return Ort::Value::CreateTensor<T>(mem,data,accumulate(shape.begin(),shape.end(),I(1),multiplies<I>()),shape.data(),shape.size());
}
static I count(const Ort::Value &v){return v.GetTensorTypeAndShapeInfo().GetElementCount();}
struct Pool {
    F sum,energy;
    void add(const F &x,int d){
        if(sum.empty()){sum.resize(x.size());energy.resize(x.size()/d);}
        check(x.size()==sum.size() && x.size()%d==0,"Profil boyutu uyuşmuyor.");
        for(size_t i=0;i<x.size();i+=d){
            float e=0;
            for(int j=0;j<d;j++){sum[i+j]+=x[i+j];e+=x[i+j]*x[i+j];}
            energy[i/d]+=sqrt(e);
        }
    }
    F finish(int n,int d){
        for(size_t i=0;i<sum.size();i+=d){
            float k=energy[i/d]/(n*max(1.e-6f,sqrt(inner_product(sum.begin()+i,sum.begin()+i+d,sum.begin()+i,0.f))));
            for(int j=0;j<d;j++)sum[i+j]*=k;
        }
        return std::move(sum);
    }
};
struct Profile {F features,speaker,mel;Ids codes;};
static Profile profile(Net &encoder,const vector<string> &takes,Progress tick){
    Profile p;Pool ac,sp;
    int n=int(takes.size());
    for(int i=0;i<n;i++){
        check(tick(3+i*23/n),"Durduruldu.");
        auto x=audio(takes[i]);
        int width=min(int(x.size()),240000),nw=(int(x.size())+239999)/240000;
        F f,s;
        for(int k=0;k<nw;k++){
            Values input;input.push_back(tensor(x.data()+k*(int(x.size())-width)/max(1,nw-1),{1,width}));
            auto y=encoder.run(input);
            for(int j:{0,2}){
                F &dst=j?s:f;dst.resize(count(y[j]));
                auto src=y[j].GetTensorData<float>();
                for(size_t z=0;z<dst.size();z++)dst[z]+=src[z]/nw;
            }
            if(k)continue;
            auto c=y[1].GetTensorData<I>(); auto m=y[3].GetTensorData<float>();
            int avail=int(min(count(y[1]),count(y[3])/160)),len=min(avail,240/n+(i<240%n));
            check(len>0,"Eksik konuşma.");
            F energy(avail+1);
            for(int j=0;j<avail;j++){
                float e=0;
                for(int z=j*960;z<min(width,(j+1)*960);++z)e+=x[z]*x[z];
                energy[j+1]=energy[j]+sqrt(e);
            }
            int start=0;
            for(int j=1;j+len<=avail;j++)if(energy[j+len]-energy[j]>energy[start+len]-energy[start])start=j;
            p.codes.insert(p.codes.end(),c+start,c+start+len);
            p.mel.insert(p.mel.end(),m+160*start,m+160*(start+len));
        }
        ac.add(f,1024);sp.add(s,192);
    }
    p.features=ac.finish(n,1024);p.speaker=sp.finish(n,192);return p;
}
static Ids predict(Net &embed,Net &lm,Profile &p,Ids ids,float level,Progress tick,int limit,float penalty){
    Ids pos,seq;
    for(int i=0;i<int(ids.size());i++)pos.push_back(ids[i]>=6561?0:i-1);
    Values state;I width=0;float empty=0;
    vector<bool> used(8194);used[6561]=true;
    for(int i=0;i<limit;++i){
        if(i%4==0)check(tick(i*100/limit),"Durduruldu.");
        Values args;
        args.push_back(tensor(ids.data(),{1,I(ids.size())}));
        args.push_back(tensor(pos.data(),{1,I(pos.size())}));
        args.push_back(tensor(&level,{1}));
        auto e=embed.run(args);
        F first;
        Values inputs;
        if(!i){
            auto v=e[0].GetTensorData<float>();first=p.features;
            first.insert(first.end(),v,v+count(e[0]));width=I(first.size()/1024);
            inputs.push_back(tensor(first.data(),{1,width,1024}));
        }else inputs.push_back(std::move(e[0]));
        Ids mask(width+i,1);inputs.push_back(tensor(mask.data(),{1,width+i}));
        for(int k=1;k<=60;++k)inputs.push_back(i?std::move(state.at(k)):tensor(&empty,{1,16,0,64}));
        state=lm.run(inputs);
        int vocab=int(state[0].GetTensorTypeAndShapeInfo().GetShape().back());
        check(vocab==8194,"Sözlük sürümü uyumsuz.");
        auto a=state[0].GetTensorMutableData<float>()+count(state[0])-vocab;
        for(int t=0;t<vocab;++t)if(used[t])a[t]*=a[t]<0?penalty:1.f/penalty;
        if(penalty>1.25f && i>3)
            for(int n=2;n<i;n++)if(seq[n-2]==seq[i-2] && seq[n-1]==seq[i-1])a[seq[n]]=-1e9f;
        I token=max_element(a,a+vocab)-a;
        if(token==6562)return seq;
        used[token]=true;seq.push_back(token);ids={token};pos={i+1};
        for(int k=8;k<=min(36,int(seq.size()/3));k++)
            if(equal(seq.end()-k,seq.end(),seq.end()-2*k) && equal(seq.end()-k,seq.end(),seq.end()-3*k))return {};
    }
    return {};
}
// Waveform-similarity overlap-add. Align each grain with the previous tail.
static F tempo(const F &x,float seconds) {
    if(!seconds)return x;
    double ratio=seconds*24000./x.size();
    check(isfinite(ratio) && ratio>=.75 && ratio<=1.35,"Doğal süre "+to_string(int(round(x.size()/2400.))*.1).substr(0,to_string(int(x.size()/24000)).size()+2)+" sn. Buna daha yakın bir süre seç.");
    int len=int(round(seconds*24000)),hop=720;
    check(len>2*hop && x.size()>2*hop,"Okuma çok kısa.");
    F y(len);copy_n(x.begin(),hop,y.begin());
    int prev=0;
    for(int j=hop;j<len;j+=hop){
        int goal=int(round(j/ratio)),best=clamp(goal,0,int(x.size())-2*hop);
        double high=-2;
        for(int k=max(0,goal-240);k<=min(int(x.size())-2*hop,goal+240);k+=3){
            double xy=0,xx=0,yy=0;
            for(int i=0;i<hop;i+=4){
                float a=x[prev+hop+i],b=x[k+i];xy+=a*b;xx+=a*a;yy+=b*b;
            }
            double q=xy/sqrt(1e-15+xx*yy)-.00008*abs(k-goal);
            if(q>high){best=k;high=q;}
        }
        for(int i=0;i<hop && j+i<len;i++){
            float t=float(i)/hop;
            y[j+i]=x[prev+hop+i]*(1-t)+x[best+i]*t;
        }
        prev=best;
    }
    return y;
}
static void save(const string &path,F &y){
    float peak=0;
    for(float v:y)peak=max(peak,abs(v));
    check(peak>.001 && isfinite(peak),"Ses üretilemedi.");
    ofstream file(path,ios::binary|ios::trunc);
    auto u32=[&](uint32_t n){file.write((char*)&n,4);};
    file.write("RIFF",4);u32(36+2*y.size());file.write("WAVEfmt ",8);u32(16);u32(65537);u32(24000);u32(48000);u32(1048578);
    file.write("data",4);u32(2*y.size());
    for(int i=0;i<int(y.size());++i){
        int16_t v=int16_t(clamp(y[i]/peak,-1.f,1.f)*30000*min({1.f,i/240.f,(y.size()-i)/240.f}));
        file.write((char*)&v,2);
    }
    file.close();check(bool(file),"Dosya kaydedilemedi.");
}
void speak(const string &models,const string &table,const vector<string> &takes,string text,bool english,
           float emphasis,float duration,const string &dest,Progress tick){
    check(!takes.empty() && takes.size()<=64,"1–64 kayıt gerekli.");
    auto lines=split(text);
    Tokenizer tok(table);
    vector<Ids> phrases;
    for(auto &line:lines)phrases.push_back(tok.encode(line,english));
#ifdef _WIN32
    auto h=LoadLibraryW(L"onnxruntime.dll");
    check(h!=nullptr,"DLL missing");
    Ort::InitApi(((decltype(&OrtGetApiBase))GetProcAddress(h,"OrtGetApiBase"))()->GetApi(ORT_API_VERSION));
#endif
    Ort::Env env(ORT_LOGGING_LEVEL_ERROR,"Tini");
    Profile p;check(tick(1),"Durduruldu.");
    {
        Net enc(env,models+"/speech_encoder.onnx");
        p=profile(enc,takes,tick);
    }
    check(tick(26),"Durduruldu.");
    {
        Net embed(env,models+"/embed_tokens.onnx"),lm(env,models+"/language_model_q4.onnx");
        for(size_t i=0;i<lines.size();++i){
            auto progress=[&](int q){return tick(27+int((i+q*.01)*59/lines.size()));};
            int limit=min(500,75+int(lines[i].size()*3.7));
            auto seq=predict(embed,lm,p,phrases[i],emphasis,progress,limit,1.2f);
            if(seq.empty())seq=predict(embed,lm,p,phrases[i],.36f,progress,limit,1.32f);
            check(!seq.empty(),"Cümleyi kısaltıp yeniden dene.");
            phrases[i]=std::move(seq);
        }
    }
    F y;
    {
        Net dec(env,models+"/conditional_decoder.onnx");
        int n=0;
        for(auto &seq:phrases){
            check(tick(86+12*n++/int(phrases.size())),"Durduruldu.");
            Ids all=p.codes;all.insert(all.end(),seq.begin(),seq.end());
            Values args;
            args.push_back(tensor(all.data(),{1,I(all.size())}));
            args.push_back(tensor(p.speaker.data(),{1,I(p.speaker.size())}));
            args.push_back(tensor(p.mel.data(),{1,I(p.mel.size()/80),80}));
            auto wav=dec.run(args);
            auto ptr=wav[0].GetTensorData<float>();
            if(!y.empty())y.insert(y.end(),4800,0.f);
            y.insert(y.end(),ptr,ptr+count(wav[0]));
        }
    }
    check(tick(99),"Durduruldu.");
    auto out=tempo(y,duration);save(dest,out);
}
}
