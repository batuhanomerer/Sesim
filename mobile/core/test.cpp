#include "speech.cpp"
#include <iostream>
int main(int argc,char** argv){
    try{
        if(argc<3)return 2;
        tini::Tokenizer t(argv[2]);
        if(t.encode("hello world.",true)!=tini::Ids{6563,255,708,62,84,28,2,179,79,9,0,6561,6561})return 3;
        auto tr=t.encode("merhaba, bugün hava güzel.",false);
        if(tr!=tini::Ids{6563,255,712,26,44,102,15,14,7,2,15,34,20,421,27,2,102,35,14,2,20,421,39,249,9,0,6561,6561})return 4;
        if(argc<7)return 0;
        tini::speak(argv[1],argv[2],{argv+6,argv+argc},string(argv[3])=="--tr"?"merhaba, bugün hava güzel.":argv[3],string(argv[4])=="en",.45f,0,argv[5],[](int p){cerr<<p<<' ';return true;});
    }catch(const exception&e){cerr<<e.what();return 1;}
}
