// Compare paired strokes on two sides of a triangular tip. Samples are
// gathered directly from the scan, including a reference beyond each edge.
#include <cstdint>
#include <cmath>
#include <algorithm>
#include <vector>
#include <array>
using std::max;
using std::min;
namespace {
constexpr int N=180,step=5,NR=14,NT=3,NS=10;
constexpr int idx(int t){return (t+N)%N;}
struct Pt{int a,b,lo,hi;};
struct Sample{
    Pt x[NT][NR][N][NS];
    std::array<int,2> centers[25];
    int nc=0;
    Sample(int stride){
        for(int i=-2;i<=2;i++)for(int j=-2;j<=2;j++) if(i*i+j*j<=5)centers[nc++]={i*4,j*4};
        for(int t=0;t<NT;t++)for(int r=0;r<NR;r++)for(int a=0;a<N;a++){
            double radius=21+step*r;
            double offset=.16+t*.09;
            double z=a*2.*acos(-1.)/N;
            double c=cos(z),s=sin(z);
            for(int j=0;j<NS;j++){
                double frac=.42+.55*j/(NS-1),q=radius*frac;
                double left=(1.-frac)*radius*offset+.85;
                double bg=std::max(3.2,.095*radius);
                auto at=[&](double v){return (int)lround(q*c-v*s)+stride*(int)lround(q*s+v*c);};
                x[t][r][a][j]=Pt{at(-left),at(left),at(-left-bg),at(left+bg)};
            }
        }
    }
};
// An alternative fit allows unequal intervals. Set the origin to the strongest
// response on this profile, then consider all cycles of k maxima and score the
// closure gap as well. A weak peak can shift within its local neighbourhood.
void flex(float* q,float shift,float* out){
    float m=0,var=0;
    for(int a=0;a<N;a++){m+=q[a];var+=q[a]*q[a];}
    m/=N;
    float sd=sqrt(max(0.f,var/N-m*m))+.04f;
    int start=std::max_element(q,q+N)-q;
    float a[2][N+1];int loc[N+1],n=0;
    for(int i=0;i<N;i++){
        int j=idx(i+start);
        if(i>0&&(q[j]<q[idx(j+1)]||q[j]<=q[idx(j-1)]))continue;
        loc[n]=i;
        a[0][n]=q[j]-m;
        float l=0,h=0;
        for(int d=7;d<=13;d++){l+=q[idx(j-d)];h+=q[idx(j+d)];}
        a[1][n]=q[j]-(l+h)/14;
        n++;
    }
    loc[n]=N;
    for(int k=5;k<=10;k++)for(int t=0;t<2;t++){
        float u[2][N+1],v[2][N+1];
        for(int i=0;i<2;i++){
            std::fill(u[i],u[i]+n+1,-100.f);
            u[i][0]=a[t][0];
        }
        for(int hop=1;hop<=k;hop++){
            std::fill(v[0],v[0]+n+1,-100.f);
            std::fill(v[1],v[1]+n+1,-100.f);
            for(int j=hop==k?n:hop;j<(hop==k?n+1:n);j++){
                if(j<hop||loc[j]*k < .50f*hop*N || loc[j]*k>1.8f*hop*N || (N-loc[j])*k<.50f*(k-hop)*N)continue;
                float val=j==n?0.f:a[t][j];
                for(int l=j-1;l>=hop-1;l--){
                    int gap=loc[j]-loc[l];
                    float frac=(float)(gap*k)/N-1.f;
                    if(frac>.81f)break;
                    if(frac<-.53f)continue;
                    float cost=frac*frac*sd;
                    v[0][j]=max(v[0][j],u[0][l]+val-3.5f*cost);
                    v[1][j]=max(v[1][j],u[1][l]+val-9.f*cost);
                }
            }
            for(int i=0;i<2;i++)std::copy(v[i],v[i]+n+1,u[i]);
        }
        for(int i=0;i<2;i++){
            int j=6*(t*4+i*2)+k-5;
            out[j]=max(out[j],u[i][n]/k-shift);
            out[j+6]=max(out[j+6],u[i][n]/sqrtf(k*7.f)-shift);
        }
    }
}
}
extern "C" void wedges(const float* origin,int stride,float* out){
    Sample look(stride);
    float v[NR][N],p[N],q[N],top[N],base[N];
    for(int i=0;i<14*6;i++)out[i]=-1.e5;
    for(int c=0;c<look.nc;c++){
        int dx=look.centers[c][0],dy=look.centers[c][1];
        const float* im=origin+stride*dy+dx;
        float shift=.00047f*(dx*dx+dy*dy);
        for(int r=0;r<NR;r++)for(int a=0;a<N;a++){
            float best=-100.f;
            for(int t=0;t<NT;t++){
                float b=0,d=0;
                for(auto sample:look.x[t][r][a]){
                    b+=im[sample.a]-im[sample.lo];
                    d+=im[sample.b]-im[sample.hi];
                }
                best=max(best,(.38f*(b+d)+.24f*min(b,d))/NS);
            }
            v[r][a]=best;
        }
        for(int r=1;r<NR;r+=2){
            for(int a=0;a<N;a++){
                float best=-100.f;
                for(int s=max(0,r-4);s<min(NR,r+5);s++){
                    float penalty=(float)(s-r)/(4+r);
                    best=max(best,v[s][a]-2.2f*penalty*penalty);
                }
                p[a]=best;
            }
            for(int a=0;a<N;a++){
                q[a]=.16f*p[idx(a-2)]+.21f*p[idx(a-1)]+.26f*p[a]+.21f*p[idx(a+1)]+.16f*p[idx(a+2)];
            }
            for(int a=0;a<N;a++){
                top[a]=q[a];base[a]=q[a];
                for(int d=-8;d<=8;d++){
                    top[a]=max(top[a],q[idx(a+d)]-.006f*d*d);
                    base[a]=min(base[a],q[idx(a+d)]+.004f*d*d);
                }
            }
            flex(q,shift,out+36);
            for(int k=5;k<=10;k++)for(int i=0;i*k<N;i++){
                float s=0,floor=0,low=5,raw=0,weak=5;
                for(int j=0;j<k;j++){
                    int a=idx(i+(N*j+k/2)/k),b=idx(i+(N*j+N/2+k/2)/k);
                    s+=top[a];
                    low=min(low,top[a]);
                    raw+=q[a]-q[b];
                    floor+=base[b];
                    weak=min(weak,top[a]-base[b]);
                }
                const float val[6]={s/k,(s-floor)/k,raw/k,.7f*s/k+.3f*low,
                    .7f*(s-floor)/k+.3f*weak,(s-.42f*floor)/k+.12f*low};
                for(int j=0;j<6;j++){
                    float &previous=out[6*j+k-5];
                    previous=max(previous,val[j]-shift);
                }
            }
        }
    }
}
