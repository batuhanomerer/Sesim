#import <Foundation/Foundation.h>
NS_ASSUME_NONNULL_BEGIN
FOUNDATION_EXPORT NSString * _Nullable TiniCheck(NSString *path);
FOUNDATION_EXPORT NSString * _Nullable TiniSpeak(NSString *root, NSString *table, NSArray<NSString *> *takes, NSString *text, BOOL english, float level, float duration, NSString *dest, BOOL (^progress)(int));
NS_ASSUME_NONNULL_END
