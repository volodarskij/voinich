// Index all starts of the candidate text. Fixed letters retain their identity,
// unknown ones are numbered in order of occurrence. Every hit is rechecked.
#include <cstdint>
#include <array>
#include <fstream>
#include <iostream>
#include <vector>
#include <algorithm>
#include <string>
using namespace std;
constexpr int K=8, M=(1<<20)-1;
using Table=array<uint8_t,128>;
Table plain{},cipher{};
uint64_t code(const char* x,const Table &known) {
    auto t=known;
    uint8_t fresh=1;uint64_t w=0;
    for(int j=0;j<K;++j){
        auto &c=t[(unsigned char)x[j]];
        if(!c)c=fresh++;
        w=(w<<7)|c;
    }
    return w;
}
inline uint32_t bucket(uint64_t a){return (a*0x9E3779B185EBCA87ull)>>(64-20);}
struct Where{int row, start, next;uint64_t hash;};
int main(int argc,char** argv){
    if(argc!=5)return 2;
    ios::sync_with_stdio(false);cin.tie(nullptr);
    string a=argv[1],b=argv[2],s;
    if(a.size()!=b.size())return 2;
    for(int i=0;i<(int)a.size();i++){
        auto x=(int)a[i],y=(int)b[i];
        if(plain[y]||cipher[x])return 3;
        cipher[x]=y;plain[y]=y;
    }
    ifstream f(argv[3]),bank(argv[4]);if(!f||!bank)return 4;
    vector<int> head(M+1,-1);vector<Where> where;vector<string> seq;
    while(getline(f,s)){
        int k=seq.size();
        for(int i=0;i+K<=(int)s.size();i++){
            uint64_t h=code(s.data()+i,cipher);
            auto &top=head[bucket(h)];
            int p=where.size();where.push_back({k,i,top,h});top=p;
        }
        seq.push_back(s);
    }
    int r=-1;
    while(getline(bank,s)){
        ++r;
        for(int i=0;i+K<=(int)s.size();i++){
            uint64_t h=code(s.data()+i,plain);
            for(int j=head[bucket(h)];j!=-1;j=where[j].next){
                auto &e=where[j];
                if(h!=e.hash)continue;
                auto &q=seq[e.row]; int n=min(q.size()-e.start,s.size()-i),v=0;
                auto z=cipher,u=plain;
                int assigned=0,forecast=0;
                for(;v<n;v++){
                    auto x=(int)q[e.start+v], y=(int)s[i+v];
                    if(z[x]){
                        if(z[x]!=y)break;
                        if(cipher[x]){assigned++;if(v>=35&&v<59)forecast++;}
                        else if(v>=35&&v<59&&q.find((char)x,e.start)<(size_t)e.start+35)forecast++;
                    }else{
                        if(u[y])break;
                        z[x]=y;u[y]=y;
                    }
                }
                if(v<K)return 5;
                cout<<e.row<<' '<<e.start<<' '<<r<<' '<<i<<' '<<v<<' '<<assigned<<' '<<forecast<<'\n';
            }
        }
    }
}
