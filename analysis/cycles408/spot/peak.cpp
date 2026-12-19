// Maxima in position and angle for every sign and parity, on one scale.
// The numerical image is owned by Python. All loops bounded by the supplied shape.
#include <cstdint>
#include <vector>
#include <array>
#include <algorithm>
#include <cmath>
using std::vector;
using std::max;
using std::min;
extern "C" int get_peaks(const float* V, int H, int W, int C, int T, float threshold,
                         float* buf, int cap){
    int n=0,s=C*T;
    for(int y=1;y<H-1;++y)for(int x=1;x<W-1;++x){
        const int base=(y*W+x)*s;
        for(int k=0;k<C;k++)for(int t=0;t<T;t++){
            int i=base+k*T+t;
            float v=V[i];
            if(!(v>=threshold))continue;
            int left=t==0?T-1:-1,right=t==T-1?1-T:1;
            if(v<=V[i+left] || v<V[i+right])continue;
            bool ok=true;
            for(int dy=-1;dy<=1 && ok;dy++)for(int dx=-1;dx<=1;dx++){
                if(!dy&&!dx)continue;
                int j=i+(dx+dy*W)*s;
                if(v<max(V[j],max(V[j+left],V[j+right])) || (v==V[j]&&j<i)){
                    ok=false;
                    break;
                }
            }
            if(!ok)continue;
            if(n>=cap)return -1;
            float* out=buf+5*n;
            out[0]=x;out[1]=y;out[2]=k;out[3]=t;out[4]=v;
            n++;
        }
    }
    return n;
}
static inline double wrap(double a){return a-360*std::floor((a+180)/360);}
struct Hit{float x,y,angle,scale,val;};
static_assert(sizeof(Hit)==5*sizeof(float));
extern "C" int assemble(int W,int H,int mir,const Hit* first,int n,const Hit* second,int m,
                        float threshold,float* out,int cap){
    constexpr int stride=64;
    int w=(W+stride-1)/stride,h=(H+stride-1)/stride;
    vector<vector<int>> grid(w*h);
    auto cx=[w](double x){return min(w-1,max(0,int(x/stride)));};
    auto cy=[h](double y){return min(h-1,max(0,int(y/stride)));};
    for(int i=0;i<n;++i){const auto& a=first[i];grid[cy(a.y)*w+cx(a.x)].push_back(i);}
    int q=0;
    for(int j=0;j<m;j++){
        const auto& b=second[j];
        int x=cx(b.x),y=cy(b.y);
        for(int v=max(0,y-2);v<=min(h-1,y+2);v++)for(int u=max(0,x-2);u<=min(w-1,x+2);u++){
            const auto& g=grid[v*w+u];
            for(int i:g){
                const auto& a=first[i];
                float av=(a.val+b.val)*.5f;
                if(av<threshold)continue;
                double ratio=a.scale/b.scale;
                if(ratio>1.55 || ratio<1./1.55)continue;
                double dx=b.x-a.x,dy=b.y-a.y,d2=dx*dx+dy*dy;
                if(d2<35*35||d2>125*125)continue;
                double off=wrap(a.angle-b.angle);
                if(std::abs(off)>45.01)continue;
                double r=std::sqrt(d2),step=r/std::sqrt(a.scale*b.scale);
                if(step<42||step>118)continue;
                double angle=std::atan2(dy,dx)*(180./3.14159265358979323846);
                double t=b.angle+off*.5;
                for(int dir=0;dir<=1;dir++){
                    double want=dir?90:(mir?180:0),err=wrap(angle+t-want);
                    if(std::abs(err)>26)continue;
                    float score=av-.14f*std::abs(a.val-b.val)-.000055*err*err-.000018*off*off
                                -.000014*(step-77)*(step-77)-.060*std::abs(1-ratio);
                    if(score<threshold)continue;
                    if(q>=cap)return -1;
                    float *p=out+q*9;
                    p[0]=score;p[1]=i;p[2]=j;p[3]=dir;p[4]=r;p[5]=step;
                    p[6]=err;p[7]=off;p[8]=angle;
                    ++q;
                }
            }
        }
    }
    return q;
}
// Four adjacent query positions share the reference vectors.
// Keep accumulations in a fixed order; compilation disables fused rounding.
template<int D>
static void dense(const float* field,int count,int width,int stride,
                  const int* offsets,int n,const float* kernel,float* buf){
    static constexpr int B=4;
    alignas(64) float sums[B*D];
    for(int y=0;y<count;y++){
        for(int x=0;x<width;x+=B){
            int nb=std::min(B,width-x);
            std::fill(sums,sums+B*D,0.f);
            float sum[B]={},sq[B]={};
            for(int k=0;k<n;k++){
                const float* im=field+y*stride+x+offsets[k];
                const float* z=kernel+k*D;
                for(int l=0;l<B;l++){
                    const float p=l<nb?im[l]:0;
                    sum[l]+=p;sq[l]+=p*p;
                    for(int i=0;i<D;i++)sums[l*D+i]+=z[i]*p;
                }
            }
            for(int l=0;l<nb;l++){
                float en=sq[l]-sum[l]*sum[l]/float(n);
                float c=en>.14f?1.f/std::sqrt(en):0;
                float* out=buf+((y*width+x+l)*D);
                for(int i=0;i<D;++i)out[i]=sums[l*D+i]*c;
            }
        }
    }
}
extern "C" int conv(const float* im,int h,int w,int ws,const int* offsets,
                     int n,const float* k,int d,float* out){
    switch(d){
#define GET(z) case z: dense<z>(im,h,w,ws,offsets,n,k,out);return 1
        GET(24);GET(32);GET(48);GET(64);GET(72);GET(96);GET(128);GET(144);GET(192);
#undef GET
        default:return 0;
    }
}
