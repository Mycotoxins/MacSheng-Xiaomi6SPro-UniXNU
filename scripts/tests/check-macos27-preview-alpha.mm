#import <CoreImage/CoreImage.h>
#import <Foundation/Foundation.h>
#import <Quartz/Quartz.h>
#import <objc/message.h>
#import <objc/runtime.h>
#include <float.h>
#include <math.h>
#include "ShengPreviewAlpha.h"
static void readPixel(CIContext *ctx, CIImage *image, CGColorSpaceRef cs, float *out) {
    [ctx render:image toBitmap:out rowBytes:16 bounds:CGRectMake(0,0,1,1) format:kCIFormatRGBAf colorSpace:cs];
}
int main(int argc, __attribute__((unused)) char **argv) {
    @autoreleasepool {
        Class c=NSClassFromString(@"IKImageContentView");
        SEL sel=sel_registerName("_clampImageAlphaTo01:colorSpace:");
        Method meth=class_getClassMethod(c,sel);
        printf("class=%s method=%s\n",c?class_getName(c):"none",meth?method_getTypeEncoding(meth):"none");
        CGColorSpaceRef cs=CGColorSpaceCreateWithName(kCGColorSpaceExtendedLinearSRGB);
        CIContext *ctx=[CIContext contextWithOptions:@{kCIContextUseSoftwareRenderer:@YES,
                kCIContextWorkingColorSpace:(__bridge id)cs,kCIContextOutputColorSpace:(__bridge id)cs,
                kCIContextWorkingFormat:@(kCIFormatRGBAf)}];
        const float fixtures[][4]={{0.8f,0.2f,0.1f,1.f},{0.2f,0.1f,0.f,0.5f},
             {1.6f,-0.2f,0.2f,1.f},{0.8f,0.2f,0.1f,1.25f},{0.1f,0.2f,0.3f,-0.25f}};
        const bool compare=argc==1;
        if (compare && !meth) return 2;
        int failures=0;
        size_t count=sizeof(fixtures)/sizeof(fixtures[0]);
        for(size_t i=0;i<count;i++){
            CIImage *input=[CIImage imageWithBitmapData:[NSData dataWithBytes:fixtures[i] length:16]
               bytesPerRow:16 size:CGSizeMake(1,1) format:kCIFormatRGBAf colorSpace:cs];
            CIImage *fallback=shengPreviewClampAlpha(input);
            if(!fallback || !CGRectEqualToRect(input.extent,fallback.extent)) return 5;
            float a[4]={},b[4]={};
            readPixel(ctx,fallback,cs,b);
            if(compare) {
              CIImage *ref=((id(*)(id,SEL,id,CGColorSpaceRef))objc_msgSend)(c,sel,input,cs);
              if(!ref) return 3;
              readPixel(ctx,ref,cs,a);
              for(unsigned k=0;k<4;k++) if(fabsf(a[k]-b[k])>0.0002f) failures++;
            }
            printf("case %zu reference %.5f %.5f %.5f %.5f candidate %.5f %.5f %.5f %.5f\n",
                i,a[0],a[1],a[2],a[3],b[0],b[1],b[2],b[3]);
        }
        CGColorSpaceRelease(cs);
        return failures?4:0;
    }
}
