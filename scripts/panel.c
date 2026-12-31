#include <CoreGraphics/CoreGraphics.h>
#include <CoreFoundation/CoreFoundation.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <poll.h>
#include <unistd.h>
#include <signal.h>
static volatile sig_atomic_t stop;
static void caught(int sig){stop=sig;}
static void show(const char *tag, CGDisplayModeRef m){
 if(!m) return;
 printf("%s %zu x %zu -> %zu x %zu | %.3f Hz | id=%d\n",tag,
 CGDisplayModeGetWidth(m),CGDisplayModeGetHeight(m),
 CGDisplayModeGetPixelWidth(m),CGDisplayModeGetPixelHeight(m),
 CGDisplayModeGetRefreshRate(m),CGDisplayModeGetIODisplayModeID(m));
}
static int retina(CGDisplayModeRef m){
 return m && CGDisplayModeGetWidth(m)==1440 && CGDisplayModeGetHeight(m)==900 &&
 CGDisplayModeGetPixelWidth(m)==2880 && CGDisplayModeGetPixelHeight(m)==1800;
}
int main(int argc,char **argv){
 setbuf(stdout,NULL);
 CGDirectDisplayID ds[16],d=0;uint32_t n=0;
 if(CGGetActiveDisplayList(16,ds,&n)!=kCGErrorSuccess)return 1;
 for(unsigned i=0;i<n;i++) if(CGDisplayIsBuiltin(ds[i]))d=ds[i];
 if(!d){puts("未发现活动内屏。");return 1;}
 CGDisplayModeRef orig=CGDisplayCopyDisplayMode(d),best=NULL;
 if(!orig)return 1;
 show("当前逻辑尺寸 -> 实际像素",orig);
 const void *keys[]={kCGDisplayShowDuplicateLowResolutionModes};
 const void *values[]={kCFBooleanTrue};
 CFDictionaryRef opts=CFDictionaryCreate(NULL,keys,values,1,&kCFTypeDictionaryKeyCallBacks,&kCFTypeDictionaryValueCallBacks);
 CFArrayRef modes=CGDisplayCopyAllDisplayModes(d,opts);
 if(!modes)return 1;
 for(CFIndex i=0;i<CFArrayGetCount(modes);i++){
  CGDisplayModeRef m=(CGDisplayModeRef)CFArrayGetValueAtIndex(modes,i);
  if(i<60)show("可选",m);
  if(retina(m)&&CGDisplayModeIsUsableForDesktopGUI(m)){
   double hz=CGDisplayModeGetRefreshRate(m);
   if(!best || hz==CGDisplayModeGetRefreshRate(orig))best=m;
  }
 }
 if(retina(orig)){puts("已启用内屏 1440×900 HiDPI（2×）。");return 0;}
 if(!best){puts("系统尚未提供 1440×900 真 2× 模式，不强制修改。");return 0;}
 if(argc!=2 || strcmp(argv[1],"--try")){puts("可试用 1440×900 HiDPI。");return 0;}
 if(n!=1||!isatty(STDIN_FILENO)||CGDisplayIsInMirrorSet(d)){puts("请断开其他显示器并在本机终端运行。");return 1;}
 signal(SIGINT,caught);signal(SIGHUP,caught);signal(SIGTERM,caught);
 puts("将试用 1440×900 HiDPI。若黑屏，不要操作，等 20 秒后尝试恢复。");
 if(CGDisplaySetDisplayMode(d,best,NULL)!=kCGErrorSuccess){puts("系统拒绝切换。");return 1;}
 sleep(1);
 CGDisplayModeRef current=CGDisplayCopyDisplayMode(d);show("切换后",current);
 if(retina(current)&&!stop){
  puts("20 秒内输入 y 并回车可保留本次会话的模式，其他输入或超时会恢复。");
  struct pollfd f={STDIN_FILENO,POLLIN,0};char buf[16];
  if(poll(&f,1,20000)>0 && !stop && (f.revents&POLLIN) && fgets(buf,sizeof(buf),stdin) && !strcmp(buf,"y\n")){puts("已保留当前模式。");return 0;}
 }
 if(CGDisplaySetDisplayMode(d,orig,NULL)!=kCGErrorSuccess){puts("恢复请求失败，请重新启动。");return 2;}
 puts("已请求恢复原模式。");return 0;
}
