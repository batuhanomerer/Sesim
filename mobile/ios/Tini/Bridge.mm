#import "Bridge.h"
#include "../../core/speech.h"
#include <exception>
NSString *TiniCheck(NSString *path) {
    try { tini::validate(path.fileSystemRepresentation); return nil; }
    catch(const std::exception &e){return [NSString stringWithUTF8String:e.what()] ?: @"Kayıt okunamadı.";}
}
NSString *TiniSpeak(NSString *root, NSString *table, NSArray<NSString *> *takes, NSString *text, BOOL english, float level, float duration, NSString *dest, BOOL (^progress)(int)) {
    try {
        std::vector<std::string> refs;
        for(NSString *v in takes)refs.emplace_back(v.fileSystemRepresentation);
        tini::speak(root.fileSystemRepresentation,table.fileSystemRepresentation,refs,text.UTF8String,english,level,duration,dest.fileSystemRepresentation,[&](int p){return progress(p)==YES;});
        return nil;
    } catch(const std::exception &e){return [NSString stringWithUTF8String:e.what()] ?: @"Ses üretilemedi.";}
}
