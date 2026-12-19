#include <bits/stdc++.h>
using namespace std;
// Target factored by its four recurring letters:
// D E U S D E U S [M] E U S [R] E S [P I C] E (I)
void check(string const& x, int row){
  const int n=x.size(); if(n<19)return;
  vector<int> prev(n), nxt(n+1,n);
  int last[256]; fill(last,last+256,-1);
  for(int j=0;j<n;++j){
    int &v=last[(int)x[j]];
    if(v!=-1)nxt[v]=j;
    prev[j]=v;v=j;
  }
  for(int d=0;d+19<=n;++d){
    int d2=nxt[d],d3=nxt[d2];
    if(d2==n||d2<d+4||d3<d2+15)continue;
    int a[26],k=0;
    for(int j=d+1;j<d2;++j)if(prev[j]<d&&nxt[j]>d2)a[k++]=j;
    for(int h=0;h+2<k;h++){
      int e=a[h],e2=nxt[e],e3=nxt[e2],e4=nxt[e3],e5=nxt[e4];
      if(e5>=d3 || e2+4>e3 || e3+4>e4 || e4+5>e5)continue;
      for(int l=h+1;l+1<k;l++){
        int u=a[l],u2=nxt[u],u3=nxt[u2],u4=nxt[u3];
        if(!(e2<u2&&u2+2<e3&&e3<u3&&u3+2<e4&&e5<u4))continue;
        for(int z=l+1;z<k;z++){
          int s=a[z],s2=nxt[s],s3=nxt[s2],s4=nxt[s3],s5=nxt[s4];
          if(!(u2<s2&&s2+1<e3&&u3<s3&&s3+1<e4&&e4<s4&&s4+3<e5&&e5<s5))continue;
          auto once=[&](int i){return prev[i]<d&&nxt[i]>e5;};
          for(int m=s2+1;m<e3;m++)if(once(m))
          for(int r=s3+1;r<e4;r++)if(once(r))
          for(int p=s4+1;p<e5;p++)if(once(p))
          for(int i=p+1;i<e5;i++)if(once(i))
          for(int c=i+1;c<e5;c++)if(once(c)){
             string key;
             for(int j:{d,e,u,s,m,r,p,i,c})key+=x[j];
             int after=e5+1;
             while(after<n&&key.find(x[after])==string::npos)++after;
             bool ok=after<n&&x[after]==x[i];
             cout<<row<<' '<<d<<' '<<e5<<' '<<key<<' '<<ok<<' '<<(after<n?x[after]:'-')<<'\n';
          }
        }
      }
    }
  }
}
int main(){
 ios::sync_with_stdio(false);cin.tie(nullptr);
 string x;int j=0;
 while(cin>>x)check(x,j++);
}
