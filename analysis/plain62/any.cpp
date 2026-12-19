// Exhaustive compatibility search. One of the candidate marks in each word
// must match a single, consistent and injective spelling of a plaintext letter.
#include <cstdint>
#include <vector>
#include <string>
#include <iostream>
#include <algorithm>
#include <array>
using namespace std;
using U=uint64_t;
constexpr int K=40, W=59, STEP=W-K+1;
constexpr U UNKNOWN=(U(1)<<32)-1;
bool augment(int x, const U* d,int *assigned,U &visited){
    auto options=d[x]&~visited;
    while(options){
        int y=__builtin_ctzll(options);
        U b=U(1)<<y;options^=b;
        if(visited&b)continue;
        visited|=b;
        if(assigned[y]==-1 || augment(assigned[y],d,assigned,visited)){
            assigned[y]=x;return true;
        }
    }
    return false;
}
bool possible(const U* w,const char* s,int n,string *key=nullptr){
    U d[26]={};
    int a[32],freq[26]={},order[26],k=0;
    for(int i=0;i<n;++i){
        int x=s[i]-'a';
        if(!freq[x]++){order[k++]=x;d[x]=w[i];}
        else d[x]&=w[i];
        if(!d[x])return false;
    }
    sort(order,order+k,[&](int i,int j){int x=__builtin_popcountll(d[i]),y=__builtin_popcountll(d[j]);return x==y?i<j:x<y;});
    fill(a,a+32,-1);
    for(int i=0;i<k;++i){
        U visited=0;
        if(!augment(order[i],d,a,visited))return false;
    }
    if(key){
        key->assign(32,'.');
        for(int i=0;i<32;++i)if(a[i]!=-1)(*key)[i]=char('a'+a[i]);
    }
    return true;
}
struct Term { const U* masks; int shift; int freq; };
int main(){
    ios::sync_with_stdio(false);cin.tie(nullptr);
    int m;
    if(!(cin>>m))return 1;
    vector<U> words; vector<int> ends,starts,origin;
    for(int r=0;r<m;++r){
        int n;cin>>n;int j=words.size();
        for(int i=0;i<n;++i){
            U v;cin>>v;words.push_back(v);starts.push_back(j);ends.push_back(j+n);origin.push_back(r);
        }
    }
    int n=words.size(),nb=(n+63)/64;
    vector<int> unc(n+1);for(int i=0;i<n;++i)unc[i+1]=unc[i]+(words[i]==UNKNOWN);
    // mask[a][b] marks j where words j, j+a, j+b have a common symbol.
    vector<U> masks[K][K]; int count[K][K]={};
    for(int b=1;b<K;++b)for(int a=1;a<=b;++a){
        auto &v=masks[a][b];v.assign(nb+1,0);
        for(int i=0;i+b<n;++i){
            if((words[i]&words[i+a]&words[i+b]) && i+b<ends[i]){
                v[i>>6]|=U(1)<<(i&63);++count[a][b];
            }
        }
    }
    string text;int id=-1;
    while(cin>>text){
        ++id;int len=text.size();
        if(len<W)continue;
        for(int p=0;p+K<=len;p+=STEP){
            const auto *s=text.data()+p;
            int pos[26][K],f[26]={};
            for(int j=0;j<K;++j){int x=s[j]-'a';pos[x][f[x]++]=j;}
            Term filter[K];int r=0;
            for(int x=0;x<26;++x){
                for(int l=1;l<f[x];l+=2){
                    int j=pos[x][0],a=pos[x][l]-j,b=pos[x][min(l+1,f[x]-1)]-j;
                    filter[r++]={masks[a][b].data(),j,count[a][b]};
                }
            }
            sort(filter,filter+r,[](const Term& a,const Term& b){return a.freq<b.freq;});
            int lo=max(0,p+W-len),hi=min(p,STEP-1);
            if(lo>hi)continue;
            for(int block=0;block<nb;++block){
                U bits=~U(0);
                for(int l=0;l<r && bits;++l){
                    auto &test=filter[l]; const U *q=test.masks+block; int d=test.shift;
                    bits&=(*q>>d) | (d?q[1]<<(64-d):0);
                }
                while(bits){
                    int base=64*block+__builtin_ctzll(bits);bits&=bits-1;
                    if(base>=n || base+K>ends[base] || unc[base+K]-unc[base]>5)continue;
                    if(!possible(words.data()+base,s,K))continue;
                    for(int delta=lo;delta<=hi;++delta){
                        int st=base-delta;
                        if(st<starts[base] || st+W>ends[base] || unc[st+W]-unc[st]>5)continue;
                        string key;
                        if(possible(words.data()+st,s-delta,W,&key))
                            cout<<origin[base]<<' '<<st-starts[base]<<' '<<id<<' '<<p-delta<<' '<<key<<'\n';
                    }
                }
            }
        }
    }
}
