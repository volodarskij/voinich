#include <vector>
#include <cmath>
#include <algorithm>
using namespace std;
// x height = 20 rows; 48 columns across each glyph. Bridge in row 48.
extern "C" void measure(const unsigned char *im,double threshold,double *out) {
 const int W=48,H=51,B=44;
 auto ink=[&](int i){return im[i]<threshold;};
 auto flood=[&](int start,int bottom,bool dark,vector<char>&seen){
    vector<int> q{start};seen[start]=1;
    for(size_t j=0;j<q.size();j++){
      int x=q[j]%W,y=q[j]/W;
      for(int dy=-1;dy<=1;dy++)for(int dx=-1;dx<=1;dx++){
        if(!dark && dx*dy) continue;
        if(x+dx<0||x+dx>=W||y+dy<0||y+dy>=bottom)continue;
        int k=q[j]+dy*W+dx;
        if(!seen[k] && ink(k)==dark){q.push_back(k);seen[k]=1;}
      }
    }
    return q;
 };
 vector<char> seen(W*H);vector<int> best;double score=0;
 for(int i=0;i<W*B;i++)if(!seen[i]&&ink(i)){
    auto q=flood(i,B,true,seen);
    int l=W,r=0,a=B,b=0,n=0;
    for(int k:q){int x=k%W,y=k/W;l=min(l,x);r=max(r,x);a=min(a,y);b=max(b,y);n+=(x>=7&&x<41&&y>=12);}
    if(n<15||b-a<6||b<30||a>35||r-l<2)continue;
    double s=n/(1.+abs(l+r-47)*.04+(43-b)*.12);
    if(s>score){best=q;score=s;}
 }
 if(best.empty())return;
 int top=B,bot=0,left=W,right=0;
 double x=0,y=0;
 for(int k:best){top=min(top,k/W);bot=max(bot,k/W);left=min(left,k%W);right=max(right,k%W);x+=k%W;y+=k/W;}
 x/=best.size();y/=best.size();
 double upper=0,lower=0;int nu=0,nl=0;
 for(int k:best){if(k/W<=top+(bot-top)/3){upper+=k%W;nu++;}if(k/W>=bot-(bot-top)/3){lower+=k%W;nl++;}}
 vector<char> full(W*H);
 auto body=flood(best[0],H,true,full);
 int joined=0;
 for(int k:body) if(k/W>=48 && k%W>=5 && k%W<43)joined=1;
 vector<char> holes(W*H);
 int hole=0;
 for(int i=0;i<W*B;i++)if(!ink(i)&&!holes[i]){
    auto q=flood(i,B,false,holes);bool enclosed=true;
    for(int k:q)if(k%W<=left||k%W>=right||k/W<=top||k/W>=bot)enclosed=false;
    if(enclosed)hole=max(hole,int(q.size()));
 }
 out[0]=1;out[1]=joined;out[2]=(48-top)/20.;out[3]=(x+.5)/W;out[4]=(upper/nu-lower/nl)/W;
 out[5]=hole;out[6]=(top==0||left==0||right==47);out[7]=best.size();out[8]=(48-bot)/20.;
}
