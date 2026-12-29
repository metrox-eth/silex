/* SILEX -- standalone PCM writer for Jetson APE ADMAIF13.
   No alsa-lib, user mixer, daemon, plug-in or system config is involved in transport.
   Signed little-endian stereo at 48 kHz. The wrapper owns the mixer transaction. */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <string.h>
#include <unistd.h>
#include <sys/ioctl.h>
#include <sound/asound.h>
#define CHECK(x) do {if ((x)<0){perror(#x); return 2;}} while(0)
#define RATE 48000u
#define PERIOD 256u
#define BUF 2048u
#define MAX_FRAMES 172800u
static int16_t frames[MAX_FRAMES*2+2];
static void mask(struct snd_pcm_hw_params *h, int n,int v) {
    struct snd_mask *p=h->masks+n-SNDRV_PCM_HW_PARAM_FIRST_MASK;
    memset(p,0,sizeof(*p)); p->bits[v/32]=1u<<(v%32);
}
static void number(struct snd_pcm_hw_params *h,int n, unsigned int v){
    struct snd_interval *p=h->intervals+n-SNDRV_PCM_HW_PARAM_FIRST_INTERVAL;
    p->min=p->max=v; p->integer=1;
}
int main(int argc, char **argv){
    if(argc!=2 || strcmp(argv[1],"--bounded-stdin")!=0) return 7;
    size_t bytes=fread(frames,1,sizeof(frames),stdin);
    if (!feof(stdin)||ferror(stdin)||bytes%4||bytes<4*PERIOD||bytes>MAX_FRAMES*4)return 8;
    unsigned int n=bytes/4;
    for(unsigned i=0;i<n*2;i++) if(abs((int)frames[i])>27960) return 9;
    FILE *card_file=fopen("/proc/asound/APE/pcm12p/info","r");
    if(!card_file)return 13;
    int card=-1;
    if(fscanf(card_file,"card: %d",&card)!=1 || card<0 || card>255){fclose(card_file);return 13;}
    fclose(card_file);
    char dev[64];
    snprintf(dev,sizeof(dev),"/dev/snd/pcmC%dD12p",card);
    int fd=open(dev,O_WRONLY|O_CLOEXEC|O_NONBLOCK);
    CHECK(fd);
    struct snd_pcm_info info={0}; CHECK(ioctl(fd,SNDRV_PCM_IOCTL_INFO,&info));
    if(info.card!=card||info.device!=12||!strstr((char*)info.id,"ADMAIF13")) return 10;
    int flags=fcntl(fd,F_GETFL); CHECK(flags);CHECK(fcntl(fd,F_SETFL,flags & ~O_NONBLOCK));
    struct snd_pcm_hw_params h={0}; h.rmask=~0u;
    memset(h.masks,0xff,sizeof(h.masks));
    for(int k=0;k<=SNDRV_PCM_HW_PARAM_LAST_INTERVAL-SNDRV_PCM_HW_PARAM_FIRST_INTERVAL;k++)h.intervals[k].max=UINT_MAX;
    mask(&h,SNDRV_PCM_HW_PARAM_ACCESS,SNDRV_PCM_ACCESS_RW_INTERLEAVED);
    mask(&h,SNDRV_PCM_HW_PARAM_FORMAT,SNDRV_PCM_FORMAT_S16_LE);
    mask(&h,SNDRV_PCM_HW_PARAM_SUBFORMAT,SNDRV_PCM_SUBFORMAT_STD);
    number(&h,SNDRV_PCM_HW_PARAM_RATE,RATE);number(&h,SNDRV_PCM_HW_PARAM_CHANNELS,2);
    number(&h,SNDRV_PCM_HW_PARAM_PERIOD_SIZE,PERIOD);number(&h,SNDRV_PCM_HW_PARAM_BUFFER_SIZE,BUF);
    CHECK(ioctl(fd,SNDRV_PCM_IOCTL_HW_PARAMS,&h));
    fprintf(stderr,"rate=%u/%u interval=[%u,%u]\n",h.rate_num,h.rate_den,h.intervals[3].min,h.intervals[3].max);
    const struct snd_interval *rate=h.intervals+SNDRV_PCM_HW_PARAM_RATE-SNDRV_PCM_HW_PARAM_FIRST_INTERVAL;
    if(rate->min!=RATE||rate->max!=RATE||(h.rate_den&&h.rate_num!=RATE*h.rate_den))return 11;
    struct snd_pcm_sw_params sw={0}; sw.period_step=1;sw.avail_min=PERIOD;sw.xfer_align=1;
    sw.start_threshold=BUF;sw.stop_threshold=BUF;sw.boundary=BUF;
    while(sw.boundary*2<=LONG_MAX-BUF)sw.boundary*=2;
    CHECK(ioctl(fd,SNDRV_PCM_IOCTL_SW_PARAMS,&sw));
    CHECK(ioctl(fd,SNDRV_PCM_IOCTL_PREPARE));
    for(unsigned at=0;at<n;){
       struct snd_xferi x={.buf=frames+2*at,.frames=n-at};
       int rc=ioctl(fd,SNDRV_PCM_IOCTL_WRITEI_FRAMES,&x);
       if(rc<0&&errno==EINTR)continue;
       CHECK(rc);if(x.result<=0||x.result>(long)(n-at))return 12;
       at+=x.result;
    }
    CHECK(ioctl(fd,SNDRV_PCM_IOCTL_DRAIN));
    CHECK(close(fd));
    printf("%s 48000 Hz stereo S16_LE %u frames\n",info.id,n);return 0;
}
