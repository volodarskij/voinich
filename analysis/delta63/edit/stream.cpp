#include <algorithm>
#include <cassert>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <iostream>
#include <vector>
#include <string>
using namespace std;
using U=uint64_t;
constexpr int K=20,W=25,step=W-K+1;
template<class T> U fingerprint(const T *s){
    U h=0x94d049bb133111ebull;
    static thread_local unsigned char prev[65536]{};
    for(int j=0;j<K;++j){
        auto x=s[j];h=(h^prev[x])*0x9E3779B185EBCA87ull;
        prev[x]=j+1;
    }
    for(int j=0;j<K;++j)prev[s[j]]=0;
    return h^(h>>39);
}
int main(int argc,char**argv){
    if(argc!=2)return 2;
    ios::sync_with_stdio(false);cin.tie(nullptr);
    ifstream f(argv[1]);string bank,t;
    while(getline(f,t))bank+=t+'#';
    const int n=bank.size();if(!n)return 3;
    int size=1;
    while(size<2*n)size*=2;
    vector<int32_t> bucket(size,-1),nxt(n);
    vector<U> key(n);
    auto b=(const unsigned char*)bank.data();
    int cut=n;
    for(int i=n-1;i>=0;--i){
        if(b[i]=='#')cut=i;
        if(cut-i<K)continue;
        U h=fingerprint(b+i);
        key[i]=h;auto& a=bucket[h&(size-1)];nxt[i]=a;a=i;
    }
    uint32_t len;int index=-1;
    vector<uint16_t> q;
    unsigned char table[65536]={};uint16_t inv[256];
    while(cin.read((char*)&len,4)){
        ++index;q.resize(len);
        if(!cin.read((char*)q.data(),2*len))return 4;
        const int m=len;
        for(int p=0;p+K<=m;p+=step){
            U h=fingerprint(q.data()+p);
            for(int j=bucket[h&(size-1)];j!=-1;j=nxt[j]){
                if(key[j]!=h)continue;
                for(int d=max(0,p+W-m);d<=min({p,j,step-1});++d){
                    int y=j-d,x=p-d;
                    if(y+W>n)continue;
                    memset(inv,0,sizeof(inv));
                    int got=0,forecast=0;
                    while(x+got<m && y+got<n){
                        auto a=q[x+got];auto u=b[y+got];
                        if(a==0||u=='#')break;
                        if(table[a]!=0){
                           if(table[a]!=u)break;
                           if(got>=35&&got<59 && find(q.begin()+x,q.begin()+x+35,a)!=q.begin()+x+35)++forecast;
                        }else{
                           if(inv[u]!=0)break;
                           inv[u]=a;table[a]=u;
                        }
                        ++got;
                    }
                    if(got>=W)cout<<index<<' '<<x<<' '<<y<<' '<<got<<' '<<forecast<<'\n';
                    for(int i=0;i<got;++i)table[q[x+i]]=0;
                }
            }
        }
    }
}
