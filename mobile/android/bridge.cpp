#include "speech.h"
#include <jni.h>
#include <exception>
using namespace std;
static string raw(JNIEnv *e,jstring j){
    auto c=e->GetStringUTFChars(j,nullptr);string s(c);e->ReleaseStringUTFChars(j,c);return s;
}
extern "C" JNIEXPORT jstring JNICALL Java_studio_tini_MainActivity_validate(JNIEnv *e,jobject,jstring path){
    try{ tini::validate(raw(e,path));return nullptr; }
    catch(const exception &ex){return e->NewStringUTF(ex.what());}
}
extern "C" JNIEXPORT jstring JNICALL Java_studio_tini_MainActivity_generate(
    JNIEnv *e,jobject obj,jstring models,jstring table,jobjectArray files,jstring text,
    jboolean en,jfloat level,jfloat seconds,jstring dest){
    try{
        vector<string> refs;
        for(int i=0;i<e->GetArrayLength(files);++i){
            auto s=(jstring)e->GetObjectArrayElement(files,i);
            refs.push_back(raw(e,s));e->DeleteLocalRef(s);
        }
        auto f=e->GetMethodID(e->GetObjectClass(obj),"progress","(I)Z");
        if(!f)return nullptr;
        tini::speak(raw(e,models),raw(e,table),refs,raw(e,text),en,level,seconds,raw(e,dest),
                    [&](int p){return e->CallBooleanMethod(obj,f,p)==JNI_TRUE;});
        return nullptr;
    }catch(const exception &ex){return e->NewStringUTF(ex.what());}
}
