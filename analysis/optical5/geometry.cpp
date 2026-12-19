#include <vector>
#include <algorithm>
#include <cmath>
using namespace std;
extern "C" void geom(unsigned char* a,int h,int w,float* out,float* guard){
 int n=h*w,d[]={-w,1-w,1,1+w,w,w-1,-1,-1-w};
 vector<int> q,del;
 vector<unsigned char> seen(n),s(a,a+n);
 for(int i=0;i<n;++i)if(!a[i]&&!seen[i]){
   q={i};seen[i]=1;int l=w,r=0;bool edge=false;
   for(int j=0;j<(int)q.size();j++){
    int t=q[j],x=t%w;l=min(l,x);r=max(r,x);
    for(int k=0;k<8;k+=2){
     int u=t+d[k];if(u<0||u>=n||abs(u%w-x)>1){edge=true;continue;}
     if(!a[u]&&!seen[u]){q.push_back(u);seen[u]=1;}
    }
   }
   if(!edge&&q.size()>=6){
    out[0]++;out[1]+=q.size();
    for(int x=l;x<=r+1;x++)guard[x]+=1;
   }
 }
 auto degree=[&](int i){
   int v=0;for(int k=0;k<8;k++)v+=s[i+d[k]]&&!s[i+d[(k+1)%8]];return v;
 };
 for(int i=0;i<n;i++)if(i<w||i>=n-w||i%w==0||i%w==w-1)s[i]=0;
 for(int step=0;step<40;step++){
  int count=0;
  for(int m=0;m<2;m++){
   del.clear();
   for(int i=w;i<n-w;i++)if(s[i]){
    int b=0;for(int u:d)b+=s[i+u];
    if(b<2||b>6||degree(i)!=1)continue;
    int N=s[i-w],E=s[i+1],S=s[i+w],W=s[i-1];
    if(m?(N*E*W||N*S*W):(N*E*S||E*S*W))continue;
    del.push_back(i);
   }
   count+=del.size();for(int i:del)s[i]=0;
  }
  if(!count)break;
 }
 for(int i=w;i<n-w;i++)if(s[i]){
  int b=degree(i);out[2]+=b>=3;out[3]+=b>=4;out[4]+=b==1;
  for(int k=2;k<6;k++)if(s[i+d[k]])out[5+k-2]++;
 }
}
