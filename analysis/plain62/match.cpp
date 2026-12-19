// Index all 24-symbol equality patterns. Verify every hash hit by literal
// bidirectional maps, admitting unseen symbols only if the target is free.
#include <cstdint>
#include <vector>
#include <string>
#include <iostream>
#include <algorithm>
#include <array>
using namespace std;
using U=uint64_t;
constexpr int K=24, W=35, STEP=W-K+1;
U hashcode(const unsigned char* s) {
    unsigned char seen[256]={};
    U h=0xcbf29ce484222325ULL;
    for(int i=0;i<K;i++){
        unsigned char &p=seen[s[i]];
        h=(h^p)*0x100000001b3ULL;
        p=i+1;
    }
    return h^(h>>33);
}
struct PairMap {
    unsigned char a[256]={},b[256]={};
    inline bool put(unsigned char x,unsigned char y){
        if(x=='|' || y=='#')return false;
        if(a[x])return a[x]==y;
        if(b[y]) return false;
        a[x]=y;b[y]=x;return true;
    }
};
int main(){
    ios::sync_with_stdio(false);cin.tie(nullptr);
    string text;
    if(!getline(cin,text))return 1;
    const int n=text.size();
    size_t buckets=1;
    while(buckets<(size_t)n*2)buckets<<=1;
    vector<int> first(buckets,-1),chain(n,-1);
    vector<U> keys(n);
    auto t=(const unsigned char*)text.data();
    int nextbreak=n;
    for(int i=n-1;i>=0;--i){
        if(text[i]=='#')nextbreak=i;
        if(nextbreak-i<K)continue;
        U h=keys[i]=hashcode(t+i);
        auto &cur=first[h&(buckets-1)];
        chain[i]=cur;cur=i;
    }
    string seq;long long id=-1;
    while(getline(cin,seq)){
        ++id;
        int m=seq.size(),br=-1;
        auto q=(const unsigned char*)seq.data();
        for(int p=0;p+K<=m;p+=STEP){
            if(br<p){
                auto j=seq.find('|',p);
                br=j==string::npos?m:int(j);
            }
            if(br-p<K)continue;
            U h=hashcode(q+p);
            for(int i=first[h&(buckets-1)];i!=-1;i=chain[i]){
                if(keys[i]!=h)continue;
                int high=min({p,i,STEP-1});
                // Each 35-block beginning at p-d contains the full seed.
                for(int d=max(0,p+W-m);d<=high;++d){
                    int x=p-d,y=i-d;
                    if(y+W>n)continue;
                    PairMap k;
                    int l=0,known=0;
                    while(x+l<m && y+l<n){
                        auto v=q[x+l],u=t[y+l];
                        if(!k.put(v,u))break;
                        if(l>=W && l<W+24){
                            // At most 24 lookups, only reached on a true match.
                            if(find(q+x,q+x+W,v)!=q+x+W)++known;
                        }
                        ++l;
                    }
                    if(l>=W)cout<<id<<' '<<x<<' '<<y<<' '<<l<<' '<<known<<'\n';
                }
            }
        }
    }
}
