// Extract measurements from all connected dark regions. No input coordinates or text.
#include <cstdint>
#include <cmath>
#include <algorithm>
#include <array>
#include <vector>
#include <cstring>
using std::vector;
using std::max;
using std::min;
using std::abs;
constexpr int NA=32,NR=8,INFO=14;
constexpr int length=INFO+NA*NR;
struct Measures {
    float x,y,rad,weight,contrast,peak,x0,y0,x1,y1,len,shortlen,axis,edges;
    float hist[NA*NR];
};
static_assert(sizeof(Measures)==length*4);
extern "C" int contrast(const uint8_t* src,int W,int H,int win,int blur,int16_t* out){
    // uint32 prefix sums wrap modulo 2^32; every local difference fits.
    int n=W*H,stride=W+1;
    std::vector<uint32_t> scan(stride*(H+1));
    for(int y=0;y<H;y++){
        uint32_t s=0;uint32_t* b=scan.data()+(y+1)*stride;
        for(int x=0;x<W;x++){
            s+=src[x+y*W];
            b[x+1]=s+(b-stride)[x+1];
        }
    }
    for(int y=0;y<H;y++)for(int x=0;x<W;x++){
        auto total=[&](int w){
            int x0=max(x-w,0),x1=min(x+w+1,W),y0=max(y-w,0),y1=min(y+w+1,H);
            uint32_t s=scan[y1*stride+x1]-scan[y1*stride+x0]-scan[y0*stride+x1]+scan[y0*stride+x0];
            int a=(x1-x0)*(y1-y0);
            return int((8*s+a/2)/a);
        };
        out[y*W+x]=total(win)-total(blur);
    }
    return n;
}
extern "C" int objects(const int16_t* c,int W,int H,int cut,Measures* output,int size){
    int n=W*H;
    vector<uint8_t> b(n);
    for(int i=0;i<n;++i)b[i]=c[i]>=cut*8;
    for(int i=0;i<W;i++)b[i]=b[n-1-i]=0;
    for(int i=0;i<H;i++)b[i*W]=b[i*W+W-1]=0;
    int count=0;
    const int delta[]={-W-1,-W,-W+1,-1,1,W-1,W,W+1};
    vector<int> q;q.reserve(8192);
    for(int k=W+1;k<n-W-1;k++){
        if(!b[k])continue;
        q.clear();q.push_back(k);b[k]=0;
        for(size_t j=0;j<q.size();j++){
            int i=q[j];
            for(int d:delta)if(b[i+d]){b[i+d]=0;q.push_back(i+d);}
        }
        int m=q.size();
        if(m<34||m>6600)continue;
        int x0=W,y0=H,x1=0,y1=0;
        double X=0,Y=0,XX=0,YY=0,XY=0,L=0,p=0;
        for(int i:q){
            int x=i%W,y=i/W;
            x0=min(x0,x);y0=min(y0,y);x1=max(x1,x);y1=max(y1,y);
            X+=x;Y+=y;XX+=x*x;XY+=x*y;YY+=y*y;
            L+=c[i];p=max(p,(double)c[i]);
        }
        int width=x1-x0+1,height=y1-y0+1;
        if(max(width,height)>156||max(width,height)<12||min(width,height)<6)continue;
        X/=m;Y/=m;
        double a=max(0.,XX/m-X*X),f=max(0.,YY/m-Y*Y),d=XY/m-X*Y;
        double r=sqrt(a+f),diff=hypot(a-f,2*d);
        if(r<4.2||r>53.)continue;
        if(count>=size)return -1;
        Measures& z=output[count++];std::memset(&z,0,sizeof(z));
        z.x=X;z.y=Y;z.rad=r;z.weight=m;z.x0=x0;z.x1=x1;z.y0=y0;z.y1=y1;
        z.contrast=L/m/8.;z.peak=p/8;
        z.len=sqrt(max(0.,(a+f+diff)*.5));
        z.shortlen=sqrt(max(0.,(a+f-diff)*.5));
        z.axis=atan2(2*d,a-f)*90./M_PI;
        int perimeter=0;
        for(int i:q){
            double x=(i%W-X)/r,y=(i/W-Y)/r;
            double radius=std::sqrt(x*x+y*y),alpha=std::atan2(y,x)*NA/(2*M_PI);
            // Bilinear voting in angle and distance from component centroid.
            double index=min(double(NR-1),max(0.,radius*3.-.5));
            int u=int(index),v=min(u+1,NR-1);
            double f=index-u;
            int k=int(floor(alpha));double t=alpha-k;
            int ka=k&(NA-1),kb=(k+1)&(NA-1);
            z.hist[u*NA+ka]+=(1-f)*(1-t);z.hist[u*NA+kb]+=(1-f)*t;
            z.hist[v*NA+ka]+=f*(1-t);z.hist[v*NA+kb]+=f*t;
            perimeter+=(c[i-1]<cut*8)+(c[i+1]<cut*8)+(c[i-W]<cut*8)+(c[i+W]<cut*8);
        }
        z.edges=perimeter;
        for(auto &x:z.hist)x=sqrt(double(x)/m);
    }
    return count;
}
// An independent second view includes all locally dark points within 2.3 radii,
// including marks which were separated by a higher threshold.
extern "C" int surrounding(const int16_t* c,int W,int H,const Measures* input,int n,Measures* output){
    for(int i=0;i<n;i++){
        const Measures& a=input[i];
        Measures& z=output[i];z=a;
        if(a.rad<7 || a.rad>29 || a.weight<80 || a.weight>1850)continue;
        std::fill(z.hist,z.hist+NA*NR,0);
        double r=a.rad,lo=max(9.,min(25.,a.peak*.20)),hi=max(lo+7.,min(66.,a.peak*.55)),weight=0;
        int step=(r>12)?2:1;
        for(int y=max(0,(int)std::floor(a.y-2.3*r));y<=min(H-1,int(a.y+2.3*r));y+=step){
          for(int x=max(0,(int)std::floor(a.x-2.3*r));x<=min(W-1,int(a.x+2.3*r));x+=step){
            double l=c[y*W+x]/8.;
            if(l<=lo)continue;
            double dx=(x-a.x)/r,dy=(y-a.y)/r;
            double radius=std::sqrt(dx*dx+dy*dy);
            if(radius>2.3)continue;
            double alpha=std::atan2(dy,dx)*NA/(2*M_PI);
            double index=min(double(NR-1),max(0.,radius*3.-.5));
            int u=int(index),v=min(u+1,NR-1);
            double f=index-u;
            int k=int(floor(alpha));double t=alpha-k;
            int ka=k&(NA-1),kb=(k+1)&(NA-1);
            double w=min(1.,(l-lo)/(hi-lo));weight+=w;
            z.hist[u*NA+ka]+=(1-f)*(1-t)*w;z.hist[u*NA+kb]+=(1-f)*t*w;
            z.hist[v*NA+ka]+=f*(1-t)*w;z.hist[v*NA+kb]+=f*t*w;
          }
        }
        for(auto &x:z.hist)x=sqrt(double(x)/max(.01,weight));
    }
    return n;
}
