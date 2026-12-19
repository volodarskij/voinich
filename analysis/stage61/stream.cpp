// For each 47-unit query all valid source offsets with <=1 wrong observation.
// Sources are separated by a sentinel, never part of a candidate.
#include <cstdint>
#include <vector>
#include <string>
#include <array>
#include <algorithm>
#include <iostream>
using namespace std;
using U = uint64_t;
struct Cond { const U* bits; int shift; };
static int cost(const unsigned char* q,const char* s,int n){
    // If a conflict occurs, the only single replacements that could
    // restore consistency are at one of the two conflicting positions.
    unsigned char seen[256]={};
    for(int i=0;i<n;++i){
        auto x=q[i];
        if(!seen[x]) seen[x]=i+1;
        else if(s[seen[x]-1]!=s[i]){
            int k=seen[x]-1;
            bool left=true,right=true;
            for(int j=k+1;j<n;++j){
                auto y=q[j];
                if(y==x){
                    if(j!=i && s[j]!=s[k]) right=false;
                    if(s[j]!=s[i]) left=false;
                    if(!left && !right) return 2;
                }else if(j>i){
                    if(!seen[y]) seen[y]=j+1;
                    else if(s[seen[y]-1]!=s[j])return 2;
                }
            }
            return 1;
        }
    }
    return 0;
}
int main(){
    ios::sync_with_stdio(false);cin.tie(nullptr);
    string text;
    if(!(cin>>text)) return 1;
    const int n=text.size(), nb=(n+63)/64;
    vector<int> left(n);
    for(int i=n-1;i>=0;--i) left[i]=text[i]=='#'?0:1+(i+1<n?left[i+1]:0);
    vector<vector<U>> bit(32,vector<U>(nb+1));
    for(int d=1;d<32;++d)
        for(int i=0;i+d<n;++i)
            if(text[i]==text[i+d])bit[d][i>>6]|=U(1)<<(i&63);
    int id,m;
    while(cin>>id>>m){
        vector<unsigned char> seq(m); int x;
        for(auto&v:seq){cin>>x; if(x<0||x>=256)return 2; v=x;}
        for(int b=0;b+32<=m;b+=16){
            const auto* q=seq.data()+b;
            // Each pair is disjoint from all others. At most one comparison
            // may fail when allowing one changed position.
            int prev[256]={}; Cond terms[16]; int r=0;
            for(int i=0;i<32;++i){
                auto& p=prev[q[i]];
                if(!p) p=i+1;
                else {terms[r++]={bit[i-p+1].data(),p-1};p=0;}
            }
            int low=max(0,b+47-m), high=min(b,15);
            if(low>high)continue;
            for(int block=0;block<nb;++block){
                U all=~U(0), almost=~U(0);
                for(int j=0;j<r && almost;++j){
                    auto c=terms[j];auto p=c.bits+block; int d=c.shift;
                    U ok=(*p>>d) | (d ? p[1]<<(64-d):0);
                    almost=(almost&ok)|all; all&=ok;
                }
                while(almost){
                    int pos=64*block+__builtin_ctzll(almost); almost&=almost-1;
                    if(pos>=n || left[pos]<32 || cost(q,text.data()+pos,32)>1) continue;
                    for(int delta=low;delta<=high && delta<=pos;++delta){
                        int st=pos-delta;
                        if(left[st]<47)continue;
                        int e=cost(q-delta,text.data()+st,47);
                        if(e<=1)cout<<id<<' '<<b-delta<<' '<<st<<' '<<e<<'\n';
                    }
                }
            }
        }
    }
}
