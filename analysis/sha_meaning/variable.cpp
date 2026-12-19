// Enumerate variable-length substitutions for A..E with a literal occurrence
// of every attested context. '#' separates unconnected runs of the sources.
#include <cstdint>
#include <iostream>
#include <string>
#include <string_view>
#include <vector>
#include <utility>
#include <array>
#include <algorithm>
#include <numeric>
#include <unordered_map>
#include <unordered_set>
using namespace std;
using Key = array<int,5>;
struct Hash {
    size_t operator()(const Key& k) const {
        size_t v=0;
        for(int x:k)v=v*1000003+x;
        return v;
    }
};
struct Node {
    unordered_map<char,int> next;
    int ident=-1;
};
struct Tree {
    vector<Node> nodes{1};
    void add(string x,int id){
        int t=0;
        for(char c:x){
            auto& out=nodes[t].next;
            if(out.count(c))t=out[c];
            else {
                int j=nodes.size();
                out[c]=j;
                t=j;
                nodes.emplace_back();
            }
        }
        nodes[t].ident=id;
    }
    vector<int> match(const string& s,int i,int step) const {
        vector<int> ids;
        int t=0;
        while(i>=0 && i<int(s.size())){
            const auto& out=nodes[t].next;
            auto p=out.find(s[i]);
            if(p==out.end())break;
            t=p->second;
            if(nodes[t].ident>=0)ids.push_back(nodes[t].ident);
            i+=step;
        }
        return ids;
    }
};

int main(){
    ios::sync_with_stdio(false);cin.tie(nullptr);
    int limit,parts;
    if(!(cin>>limit>>parts))return 1;
    string s;
    vector<int> origin;
    for(int k=0;k<parts;k++){
        int id;string block;
        if(!(cin>>id>>block) || id<0 || id>=20 || block.find('#')!=string::npos)return 2;
        s+=block;s+='#';
        origin.resize(s.size(),1<<id);
    }
    vector<string> tests;
    string pat;
    while(cin>>pat)tests.push_back(pat);
    int n=int(s.size());
    if(n==0||limit<1)return 3;
    // C and D occur cubed. All five occur squared (AA through EE).
    vector<pair<int,int>> squares;
    vector<string> value;
    unordered_map<string,int> root;
    unordered_set<int> cubes;
    for(int length=1;length<=limit;length++){
        int run=0;
        for(int i=n-length-1;i>=0;i--){
            run=(s[i]!='#' && s[i]==s[i+length])?run+1:0;
            if(run<length)continue;
            string part=s.substr(i,length);
            auto it=root.emplace(part,value.size());
            if(it.second)value.push_back(part);
            int k=it.first->second;
            squares.emplace_back(i,k);
            if(run>=2*length)cubes.insert(k);
        }
    }
    Tree backward,forward;
    for(int i=0;i<int(value.size());i++){
        const string& x=value[i];
        forward.add(x,i);
        backward.add(string(x.rbegin(),x.rend()),i);
    }
    unordered_map<int,unordered_set<int>> dc;
    for(auto [i,d]:squares)if(cubes.count(d)){
        int j=i+2*value[d].size();
        for(int c:forward.match(s,j,1))if(cubes.count(c)){
            int r=j+value[c].size();
            if(s.compare(r,value[c].size(),value[c])==0 &&
               s.compare(r+value[c].size(),value[d].size(),value[d])==0)
                dc[d].insert(c);
        }
    }
    long long edges=0;
    for(const auto& item:dc)edges+=item.second.size();
    cerr<<"roots="<<value.size()<<" cubes="<<cubes.size()<<" DDCCD="<<edges<<endl;
    // Index all literal substrings up to six times the longest possible value.
    // The comparison truncates only after that length.
    vector<int> sa(n);
    iota(sa.begin(),sa.end(),0);
    string_view view(s);
    sort(sa.begin(),sa.end(),[&](int a,int b){
        return view.substr(a,6*limit)<view.substr(b,6*limit);
    });
    unordered_map<string,int> cache;
    auto find=[&](const string& x){
        if(auto it=cache.find(x); it!=cache.end())return it->second;
        auto at=lower_bound(sa.begin(),sa.end(),x,[&](int pos,const string& needle){
            return view.substr(pos,needle.size())<needle;
        });
        int mask=0;
        for(;at!=sa.end() && view.substr(*at,x.size())==x;++at)mask|=origin[*at];
        if(cache.size()<1200000)cache.emplace(x,mask);
        return mask;
    };
    unordered_set<Key,Hash> seen;
    long long good=0;
    for(auto [i,d]:squares){
        auto it=dc.find(d);
        if(it==dc.end())continue;
        int j=i+2*value[d].size();
        auto E=forward.match(s,j,1);
        if(E.empty())continue;
        for(int c:backward.match(s,i-1,-1))if(it->second.count(c)){
            int endB=i-int(value[c].size());
            for(int b:backward.match(s,endB-1,-1)){
                int endA=endB-int(value[b].size());
                auto A=backward.match(s,endA-1,-1);
                for(int e:E){
                    string alt=value[b]+value[c]+value[d]+value[c]+value[e];
                    int mask=find(alt);
                    if(!mask)continue;
                    for(int a:A){
                        Key key{a,b,c,d,e};
                        if(!seen.insert(key).second)continue;
                        int groups=mask;
                        bool fail=false;
                        int gap=0;
                        for(const string& item:tests){
                            string x;
                            for(char ch:item)x+=value[key[ch-'A']];
                            int present=find(x);
                            if(item=="CCCC"){gap=present;continue;}
                            if(!present){fail=true;break;}
                            groups&=present;
                        }
                        if(fail)continue;
                        for(int v:key)cout<<value[v]<<' ';
                        cout<<groups<<' '<<gap<<'\n';
                        ++good;
                    }
                }
            }
        }
    }
    cerr<<"candidates="<<seen.size()<<" passed_no_gap="<<good<<endl;
}
