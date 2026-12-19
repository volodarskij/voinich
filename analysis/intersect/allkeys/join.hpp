// Join windows from three rows by ALL shared types. Hashes only prefilter.
// Input: number of rows, number of queries, row lengths and ids, query row ids.
// Output per query: hits before joining, compatible pairs, triples and examples.
#include <algorithm>
#include <array>
#include <cassert>
#include <cstdint>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <map>
#include <numeric>
#include <random>
#include <unordered_map>
#include <utility>
#include <vector>
using namespace std;
using u64=uint64_t;
using Vec=vector<int>;
using Triple=array<int,3>;
struct Row {
    Vec eva, occ;
    vector<pair<int,int>> eq;
};
Vec s,span;
vector<Row> rows;
vector<Triple> qs;
map<int,Vec> gaps;
int n,seed,cap;

void positions(Row &r) {
    const auto &v=r.eva;
    for(int i=0;i<int(v.size());i++) for(int j=0;j<i;j++)
        if(v[i]==v[j]){r.eq.emplace_back(j,i);break;}
    assert(!r.eq.empty());
    auto [a,b]=r.eq.front();
    auto [it,added]=gaps.try_emplace(b-a);
    if(added)for(int j=0;j+b-a<n;j++)if(s[j]&&s[j]==s[j+b-a])it->second.push_back(j);
    for(int p:it->second) {
        int base=p-a;
        if(base<0||span[base]<int(v.size()))continue;
        bool ok=true;
        for(auto [i,j]:r.eq)if(s[base+i]!=s[base+j]){ok=false;break;}
        if(ok)r.occ.push_back(base);
    }
}
inline u64 sig(int start, const Vec &ix) {
    u64 h=1469598103934665603ULL;
    for(int j:ix)h=(h^s[start+j])*1099511628211ULL;
    return h;
}
inline bool eq(int x,int y,const Vec &a,const Vec &b) {
    for(size_t i=0;i<a.size();i++)if(s[x+a[i]]!=s[y+b[i]])return false;
    return true;
}
inline bool overlap(int i,int p,int j,int q){return (i<j+q&&j<i+p);}

vector<Triple> solve(int id) {
    Triple q=qs[id],order={0,1,2};
    sort(order.begin(),order.end(),[&](int i,int j){
        auto a=rows[q[i]].occ.size(),b=rows[q[j]].occ.size();
        return a!=b?a<b:i<j;
    });
    auto &a=rows[q[order[0]]],&b=rows[q[order[1]]],&c=rows[q[order[2]]];
    u64 pairs=0,hits=0;
    vector<Triple> examples;
    if(!a.occ.empty()){
        Vec ab,ba,ac,ca,bc,cb;
        for(int i=0;i<int(a.eva.size());i++){
            int t=a.eva[i];
            if(find(a.eva.begin(),a.eva.end(),t)-a.eva.begin()!=i)continue;
            int k=find(b.eva.begin(),b.eva.end(),t)-b.eva.begin();
            if(k<int(b.eva.size())){ab.push_back(i);ba.push_back(k);}
            k=find(c.eva.begin(),c.eva.end(),t)-c.eva.begin();
            if(k<int(c.eva.size())){ac.push_back(i);ca.push_back(k);}
        }
        for(int i=0;i<int(b.eva.size());i++){
            int t=b.eva[i];
            if(find(b.eva.begin(),b.eva.end(),t)-b.eva.begin()!=i ||
               find(a.eva.begin(),a.eva.end(),t)!=a.eva.end())continue;
            int k=find(c.eva.begin(),c.eva.end(),t)-c.eva.begin();
            if(k<int(c.eva.size())){bc.push_back(i);cb.push_back(k);}
        }
        assert(ab.size()>=3 && ac.size()>=3);
        // Flat chains avoid allocations for each individual source position.
        auto index=[](const Vec &occ,const Vec &ix,Vec &heads,Vec &links) {
            unsigned size=8;
            while(size<occ.size()*2)size*=2;
            heads.assign(size,-1); links.resize(occ.size());
            for(int i=0;i<int(occ.size());i++){
                auto h=sig(occ[i],ix);int &j=heads[(h^(h>>32))&(size-1)];
                links[i]=j;j=i;
            }
        };
        Vec heads,links,headsC,linksC;
        index(a.occ,ab,heads,links);
        for(int y:b.occ){
            auto h=sig(y,ba);
            for(int i=heads[(h^(h>>32))&(heads.size()-1)];i>=0;i=links[i]){
                int x=a.occ[i];
                if(!eq(x,y,ab,ba)||overlap(x,a.eva.size(),y,b.eva.size()))continue;
                pairs++;
                if(headsC.empty())index(c.occ,ca,headsC,linksC);
                auto g=sig(x,ac);
                for(int j=headsC[(g^(g>>32))&(headsC.size()-1)];j>=0;j=linksC[j]){
                    int z=c.occ[j];
                    if(!eq(x,z,ac,ca)||!eq(y,z,bc,cb))continue;
                    if(overlap(x,a.eva.size(),z,c.eva.size())||overlap(y,b.eva.size(),z,c.eva.size()))continue;
                    hits++;
                    {
                        Triple t;t[order[0]]=x;t[order[1]]=y;t[order[2]]=z;examples.push_back(t);
                    }
                }
            }
        }
    }
    assert(examples.size()==hits); return examples;
}
