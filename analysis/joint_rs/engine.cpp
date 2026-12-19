// Index of modular differences of repeated groups. No dictionary or plaintext crib.
#include <algorithm>
#include <array>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <sstream>
#include <string>
#include <unordered_map>
#include <vector>
#include <stdexcept>
using namespace std;
struct Link {int p,q;int z[12];};
struct Query {string name;int n,L,H;vector<Link> edges;};
struct Book {string id,s,rev;};
struct Rule {string name;int a,b;string d;};
int mod(int x,int m){return (x%m+m)%m;}
vector<Rule> make_rules(const Query& q,int m){
    vector<Rule> r; unordered_map<string,int> seen;
    auto put=[&](string name,int i,int j,int a,int b){
        string v; for(auto& e:q.edges)v.push_back(mod(e.z[i]*a+e.z[j]*b,m));
        if(seen.emplace(v,r.size()).second)r.push_back({name,a,b,v});
    };
    put("plain",0,0,0,0);
    vector<string> names={"position","line","parity","oddline","occurrence","column"};
    for(int k=0;k<6;k++)for(int a=1;a<m;a++){
        if(k==5)put(names[k],11,11,a,0);
        else put(names[k],k,k,a,0);
    }
    for(int a=0;a<m;a++)for(int b=0;b<m;b++){
        put("period3",5,6,a,b);
        put("flip",7,8,a,b); put("carry",9,10,a,b);
        put("linepos",1,0,a,b);
    }
    return r;
}
struct Seed {
    int m;
    array<int,6> ix,l,r;
    vector<uint8_t> good;
    unordered_map<unsigned,vector<int>> buckets;
    Seed(const Query&q,const vector<Rule>& rules,int modn,array<int,6> selected):m(modn),ix(selected),good(m*m*m,0){
        for(int i=0;i<6;i++)l[i]=q.edges[ix[i]].p,r[i]=q.edges[ix[i]].q;
        for(int t=0;t<int(rules.size());t++){
            unsigned h=0;
            for(int i=0;i<6;i++){
                h=h*m+uint8_t(rules[t].d[ix[i]]);
                if(i==2)good[h]=1;
            }
            buckets[h].push_back(t);
        }
    }
    inline unsigned h3(const char *s,int i)const{
        int a=s[r[i]]-s[l[i]],b=s[r[i+1]]-s[l[i+1]],c=s[r[i+2]]-s[l[i+2]];
        return ((a+(a<0?m:0))*m+b+(b<0?m:0))*m+c+(c<0?m:0);
    }
};
struct Result {
    long long n=0, unique6=0, exact=0, near=0, survivors=0, valid=0;
    int longest=-1;string example;
    stringstream lines;
    vector<long long> track;
};
string desc(const Book&book,int at,int dir,const Rule&t){
    return book.id+"\t"+to_string(at)+"\t"+to_string(dir)+"\t"+t.name+"\t"+to_string(t.a)+"\t"+to_string(t.b);
}
string search(const Query& q,const vector<Book>& books,int m,int tolerant,int compact) {
    auto rules=make_rules(q,m);
    if(q.n<6) throw runtime_error("too few links");
    Result o; o.track.resize(q.n+1);
    // Exact six-link screen. With one error in training, the first six
    // or a disjoint second set must be exact. For 10/11 use 5 + 5/6.
    int n1=min(6,q.n/2);
    vector<array<int,6>> screens{{0,1,2,3,4,5}};
    if(tolerant){
        if(q.n<10)throw runtime_error("tolerant needs 10");
        if(n1==5)screens.push_back({0,1,2,3,4,4});
        array<int,6> second; for(int i=0;i<6;i++)second[i]=min(q.n-1,n1+i);
        screens.push_back(second);
    }
    for(int pass=0;pass<int(screens.size());pass++){
        Seed seed(q,rules,m,screens[pass]);
        for(auto&book:books)for(int dir:{1,-1}){
            const auto& text=dir==1?book.s:book.rev;
            int lim=int(text.size())-q.L;
            if(lim<0)continue;
            if(pass==0)o.n+=lim+1;
            for(int pos=0;pos<=lim;pos++){
                const char* s=text.data()+pos;
                unsigned h=seed.h3(s,0);
                if(!seed.good[h])continue;
                h=h*m*m*m+seed.h3(s,3);
                auto it=seed.buckets.find(h);
                if(it==seed.buckets.end())continue;
                if(pass==0)o.unique6++;
                for(auto id:it->second){
                    auto &t=rules[id];
                    int bad=0,first=q.n;
                    for(int i=pass?0:6;i<q.n;i++){
                        const auto&e=q.edges[i];
                        int d=s[e.q]-s[e.p];
                        if(d+(d<0?m:0)!=t.d[i]){
                            if(!bad)first=i;
                            if(++bad>tolerant)break;
                        }
                    }
                    int at=dir==1?pos:int(text.size())-pos-q.L;
                    if(!pass) {
                        o.track[first]++;
                        if(first>o.longest){o.longest=first;o.example=desc(book,at,dir,t);}
                    }else{
                        if(!bad || first>=6)continue;
                        if(n1==5 && ((pass==1 && first!=5)||(pass==2 && first>=5)))continue;
                    }
                    if(bad>tolerant)continue;
                    if(bad)o.near++;else o.exact++;
                    int available=min(q.H,lim-pos),tested=0,errors=0;
                    for(int i=q.n;i<int(q.edges.size());i++){
                        const auto &e=q.edges[i];
                        if(e.q>=q.L+available)break;
                        int d=s[e.q]-s[e.p];
                        errors+=d+(d<0?m:0)!=t.d[i];
                        tested+=e.p<q.L;
                    }
                    bool ok=available==q.H && !errors && tested>=5;
                    if(ok)o.survivors++;
                    if(available==q.H)o.valid++;
                    if(!compact || ok || !bad)
                        o.lines<<"H\t"<<q.name<<'\t'<<desc(book,at,dir,t)<<'\t'<<bad<<'\t'<<available<<'\t'<<tested<<'\t'<<errors<<'\t'<<ok<<'\n';
                }
            }
        }
    }
    stringstream out;
    out<<"S\t"<<q.name<<'\t'<<q.L<<'\t'<<q.n<<'\t'<<rules.size()<<'\t'<<o.n<<'\t'<<o.unique6<<'\t'<<o.exact<<'\t'<<o.near<<'\t'<<o.valid<<'\t'<<o.survivors<<'\t'<<o.longest<<'\n';
    if(o.longest>=0)out<<"B\t"<<q.name<<'\t'<<o.longest<<'\t'<<o.example<<'\n';
    long long tot=0;
    for(int i=q.n;i>=6;i--){tot+=o.track[i];out<<"T\t"<<q.name<<'\t'<<i<<'\t'<<tot<<'\n';}
    return out.str()+o.lines.str();
}
int main(int argc,char**argv){
    if(argc!=6)return 2;
    int m=stoi(argv[1]);ifstream corpus(argv[2]),queries(argv[3]);
    vector<Book> books;string id,s;
    while(corpus>>id>>s){
        Book b{id,s,string(s.rbegin(),s.rend())};
        for(auto z:s)if(z<'a'||z>='a'+m)throw runtime_error("bad symbol");
        books.push_back(move(b));
    }
    vector<Query> lib; Query q;int n;
    while(queries>>q.name>>q.n>>q.L>>q.H>>n){
        q.edges.resize(n);
        for(auto &e:q.edges){queries>>e.p>>e.q;for(auto &a:e.z)queries>>a;}
        if(!queries.good())throw runtime_error("read failed");
        lib.push_back(q);
    }
    if(lib.empty()||books.empty())return 3;
    int tolerant=stoi(argv[4]),compact=stoi(argv[5]);
    vector<string> replies(lib.size());
    #pragma omp parallel for schedule(dynamic)
    for(int i=0;i<int(lib.size());i++)replies[i]=search(lib[i],books,m,tolerant,compact);
    for(auto &v:replies)cout<<v;
}
