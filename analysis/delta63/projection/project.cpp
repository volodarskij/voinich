#include <tuple>
// Enumerate exactly one representative for each nonempty selection of signs in the seed.
// K=19 is the number of kept (not written) symbols. The answer includes the *maximal*
// continuation retaining the whole local key. Equal-length witnesses use deterministic order.
#include <algorithm>
#include <array>
#include <cassert>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <omp.h>
#include <sstream>
#include <string>
#include <vector>
#include <utility>
#include <numeric>
using namespace std;
using U=uint64_t;
using Bits=uint32_t;
constexpr int K=19,LIMIT=180;
constexpr U B=0x9E3779B185EBCA87ull;
const string alphabet="oeaydiklrtnqshcpfmg";
U correction[K];
inline U mix(U h){h ^= h>>33; h*=0xff51afd7ed558ccdULL;return h^(h>>33);}
struct Item{int32_t book,pos,link;uint32_t h;};
using Results=array<U,3>;
struct Corpus{
 vector<string> lib;vector<Item> items;vector<int32_t> bucket;
 U bitMask;vector<U> filter;
 Corpus(const vector<string>& books):lib(books){
    for(int j=1;j<K;++j){U x=j;for(int z=0;z<K-1-j+1;++z)x*=B;correction[j]=x;}
    size_t n=0;for(auto&s:lib)if(s.size()>=K)n+=s.size()+1-K;
    size_t b=8;while(b<n*2)b*=2;
    bucket.assign(b,-1);
    // One bit per secondary bucket, 1/64 occupancy in a typical index.
    bitMask=b*32-1;filter.assign(b/2,0);
    items.reserve(n);
    for(size_t id=0;id<lib.size();id++){
        auto&t=lib[id];int last[26];fill(last,last+26,-100);
        vector<unsigned char> next(t.size()+1); U h=0;
        for(int i=0;i<int(t.size());i++){
            int b=t[i]-'a';assert(0<=b&&b<26);int prev=last[b],d=i-prev;last[b]=i;
            h*=B;
            if(d<K){next[prev]=d;h+=d;}
            if(i>=K)h-=correction[next[i-K]];
            if(i+1>=K){
                U x=mix(h);auto &ref=bucket[x & (bucket.size()-1)];
                items.push_back({int32_t(id),i-K+1,ref,uint32_t(x>>32)});ref=items.size()-1;
                U slot=x&bitMask;filter[slot>>6]|=1ull<<(slot&63);
            }
        }
    }
 }
};
struct Key{
    int8_t mapping[19];Bits used=0;
    Key(){fill(mapping,mapping+19,-2);}
};
struct Expand{
    const string& q;
    const string& t;
    int start;
    int best=-1,stop=0,count=0;
    Key finalKey;
    // -2 is a new sign, -1 is a null. k is the count of kept symbols.
    void dfs(int i,int k,Key key,int known,int boundary){
        int n=q.size(),m=t.size()-start;
        while(i<n && k<m && k<LIMIT){
            int x=q[i],y=t[start+k]-'a';
            int p=key.mapping[x];
            if(p==-1){++i;continue;}
            if(p==-2){
                if(!(key.used>>y&1)){
                    Key other=key;
                    other.used|=(1u<<y);other.mapping[x]=y;
                    dfs(i+1,k+1,other,known,k==34?int(other.used):boundary);
                }
                key.mapping[x]=-1;++i;continue;
            }
            if(p!=y)break;
            if(k==34)boundary=key.used;
            if(35<=k && k<59 && (boundary>>y&1))++known;
            ++i;++k;
        }
        if(k>best || (k==best && known>count)){
            best=k;stop=i;count=known;finalKey=key;
        }
    }
};
struct Hit{
    int dir,a,b,book,pos,size,through,known;string mapping;
    auto tuplekey()const{return make_tuple(dir,a,b,book,pos);}
};
struct Scanner{
    const Corpus& db;
    vector<Hit> hits;
    U masks=0,steps=0,windows=0;
    void check(U h,const string &q,int st,int end,Bits keep,int dir){
        auto x=mix(h);
        U slot=x&db.bitMask;if(!(db.filter[slot>>6]>>(slot&63)&1u))return;
        for(int l=db.bucket[x&(db.bucket.size()-1)];l>=0;l=db.items[l].link){
            auto& e=db.items[l];if(e.h!=uint32_t(x>>32))continue;
            auto& t=db.lib[e.book];
            Key key;int k=0;
            for(int i=st;i<=end;++i){
                auto c=q[i];
                if(!(keep>>c&1)){key.mapping[int(c)]=-1;continue;}
                int y=t[e.pos+k]-'a';
                auto &m=key.mapping[int(c)];
                if(m==-2){
                    if(key.used>>y&1)break;
                    m=y;key.used|=1u<<y;
                }
                if(m!=y)break;
                ++k;
            }
            if(k!=K)continue;
            Expand ex{q,t,e.pos};
            ex.dfs(end+1,K,key,0,0);
            string keystr;
            for(int v:ex.finalKey.mapping)keystr+=v==-2?'?':v==-1?'.':('a'+v);
            int after=ex.stop-1;
            while(after>end && ex.finalKey.mapping[int(q[after])]==-1)--after;
            // Do not constrain signs only seen after the last kept symbol.
            Bits present=0;
            for(int j=st;j<=after;++j)present|=1u<<q[j];
            for(int j=0;j<19;++j)if(!(present>>j&1))keystr[j]='?';
            hits.push_back({dir,st,end,e.book,e.pos,ex.best,after,ex.count,keystr});
        }
    }
    void run(string q,int dir){
        if(dir<0)reverse(q.begin(),q.end());
        int n=q.size(),blocks=(n+63)/64;Bits present=0;
        vector<vector<U>> masksPer(19,vector<U>(blocks));
        int counts[19]={};
        for(int i=0;i<n;++i){
            int x=alphabet.find(q[i]);assert(x>=0&&x<19);
            q[i]=x;present|=1u<<x;
            masksPer[x][i/64]|=1ull<<(i%64);++counts[x];
        }
        vector<int> letters;
        for(int x=0;x<19;++x)if(present>>x&1)letters.push_back(x);
        vector<U> bits(blocks,0);
        vector<int> where(n);vector<unsigned char> nx(n);
        int last[19]={};
        Bits keep=0;int selected=0;
        for(unsigned it=1;it<(1u<<letters.size());++it){
            int c=letters[__builtin_ctz(it)];keep^=1u<<c;
            selected+=(keep>>c&1)?counts[c]:-counts[c];
            for(int j=0;j<blocks;++j)bits[j]^=masksPer[c][j];
            if(selected<K)continue;
            ++masks;steps+=selected-K+1;
            int k=__builtin_popcount(keep);
            fill(last,last+19,-100);
            int active=0,idx=0;U h=0;
            for(int j=0;j<blocks;++j){
                U word=bits[j];
                while(word){
                    int pos=j*64+__builtin_ctzll(word);
                    word&=word-1;
                    where[idx]=pos;nx[idx]=0;
                    int x=q[pos],prev=last[x],dist=idx-prev;
                    last[x]=idx;
                    h*=B;
                    if(dist<K){nx[prev]=dist;h+=dist;}
                    else ++active;
                    if(idx>=K){
                        int d=nx[idx-K];
                        h-=correction[d];
                        active-=!d;
                    }
                    if(idx>=K-1 && active==k){
                        ++windows;
                        check(h,q,where[idx-K+1],pos,keep,dir);
                    }
                    ++idx;
                }
            }
        }
    }
};
vector<string> lines(const char* f){
    vector<string> out;ifstream s(f);if(!s)throw runtime_error(f);string x;
    while(getline(s,x)){if(!x.empty()&&x.back()=='\r')x.pop_back();out.push_back(x);}
    return out;
}
int main(int argc,char**argv){
   if(argc!=4)return 2;
   vector<string> lib=lines(argv[1]),queries=lines(argv[2]);
   const Corpus db(lib);
   const int n=queries.size();vector<vector<Hit>> rows(n);vector<Results> stats(n);
   vector<int> ids(n);iota(ids.begin(),ids.end(),0);
   auto cost=[&](int i){Bits b=0;for(char c:queries[i])b|=1u<<alphabet.find(c);return (1ull<<__builtin_popcount(b))*queries[i].size();};
   sort(ids.begin(),ids.end(),[&](int a,int b){return cost(a)>cost(b);});
   int done=0;
   #pragma omp parallel for schedule(dynamic)
   for(int j=0;j<n;++j){
       int i=ids[j];Scanner s{db};
       for(int d:{1,-1})s.run(queries[i],d);
       sort(s.hits.begin(),s.hits.end(),[](auto& a,auto& b){return a.tuplekey()<b.tuplekey();});
       stats[i]={s.masks,s.steps,s.windows};rows[i].swap(s.hits);
       #pragma omp critical
       {++done;if(done%50==0 || done==n)cerr<<done<<"/"<<n<<" segments\n";}
   }
   ofstream out(argv[3]);if(!out)return 3;
   out<<"segment\tdirection\tfirst\tseed_end\tbook\tpos\tlength\tlast\tknown\tkey\n";
   Results total={0,0,0};U count=0;int longest=0;
   for(int i=0;i<n;++i){
       for(int j=0;j<3;++j)total[j]+=stats[i][j];
       for(auto& h:rows[i]){
           out<<i<<'\t'<<h.dir<<'\t'<<h.a<<'\t'<<h.b<<'\t'<<h.book<<'\t'<<h.pos<<'\t'<<h.size<<'\t'<<h.through<<'\t'<<h.known<<'\t'<<h.mapping<<'\n';
           ++count;longest=max(longest,h.size);
       }
   }
   for(auto x:total){cout<<x<<" ";}cout<<count<<" "<<longest<<"\n";
}
