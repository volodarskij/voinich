#include <cstdio>
#include <string>
#include <vector>
#include <iostream>
using namespace std;
// fixed ciphers: codes 0..31; state carried along the current recursion only
struct Search {
  int k=0, row=0, start=0, bestrow=-1, bestfirst=-1, pos[64]={}, winner[64]={};
  const string& target;
  int p[64], n;
  const unsigned char *s;
  int end;
  explicit Search(const string& t):target(t){
      n=t.size();int first[256];fill(first,first+256,-1);
      for(int i=0;i<n;++i){int &r=first[(unsigned char)t[i]];if(r<0)r=i;p[i]=r;}
  }
  void walk(int i,int j,unsigned skip,unsigned assigned){
    if(j>k){
      k=j;bestrow=row;bestfirst=start;for(int a=0;a<k;++a)winner[a]=pos[a];
    }
    if(k==n || j+end-i<=k)return;
    for(;i<end && j+end-i>k;++i){
      unsigned b=1u<<s[i];
      if(skip&b)continue;
      if(assigned&b){
          if(p[j]<j && s[pos[p[j]]]==s[i]){
              pos[j]=i;walk(i+1,j+1,skip,assigned);
          }
          return;
      }
      if(p[j]==j){
          pos[j]=i;walk(i+1,j+1,skip,assigned|b);
          if(k==n)return;
      }
      skip|=b;
    }
  }
  void check(const string& x){
     s=(const unsigned char*)x.data();end=x.size();
     for(start=0;start+k<end && k<n;++start){
         pos[0]=start;walk(start+1,1,0,1u<<s[start]);
     }
     ++row;
  }
};
int main(){
    ios::sync_with_stdio(false);cin.tie(nullptr);
    string alphabet="abcdefghijklmnopqrstuvwxyzABCDEF";
    int count,queries;cin>>count>>queries;
    vector<string> data(count);
    for(auto &x:data){cin>>x;for(auto &c:x){auto id=alphabet.find(c);if(id==string::npos)return 1;c=id;}}
    vector<string> texts(queries);for(auto &t:texts)cin>>t;
    vector<string> answer(queries);
    #pragma omp parallel for schedule(dynamic)
    for(int q=0;q<queries;++q){
       Search probe(texts[q]);
       for(auto &x:data)probe.check(x);
       string line=to_string(probe.k)+" "+to_string(probe.bestrow);
       for(int a=0;a<probe.k;++a)line+=" "+to_string(probe.winner[a]);
       answer[q]=line;
    }
    for(auto &line:answer)cout<<line<<'\n';
}
