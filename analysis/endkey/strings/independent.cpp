// Start with the long word. Delete X and XD, leaving the same Y.
// The starts need not have an interpretation until the very last step.
#include <algorithm>
#include <cassert>
#include <fstream>
#include <iostream>
#include <map>
#include <string>
#include <vector>
#include <set>
#include <array>
#include <unordered_set>
#include <unordered_map>
using namespace std;
using Tri=array<string,3>;
using Key=array<string,8>;
unordered_set<string> dict;
bool has(const string& s){return dict.find(s)!=dict.end();}
vector<size_t> middle(const string&p,const string&x){
    vector<size_t> out;
    for(size_t i=1;i+x.size()<p.size();++i)
        if(p.compare(i,x.size(),x)==0)out.push_back(i);
    return out;
}
bool ends(const string&s,const string&t){return s.size()>=t.size() && s.compare(s.size()-t.size(),t.size(),t)==0;}
int main(int argc,char**argv){
    ios::sync_with_stdio(false);cin.tie(nullptr);assert(argc==3);
    string w;while(cin>>w)dict.insert(w);
    unordered_map<string,vector<Tri>> hinges;
    // Compute H,X,D,Y before splitting H. H has at least P and U.
    for(const string& s:dict){
        int n=(int)s.size();
        for(int i=2;i<=n-3;++i){
            string h=s.substr(0,i);
            for(int j=i+1;j<=n-2;++j){
                if(!has(h+s.substr(j)))continue;
                for(int k=j+1;k<=n-1;++k)
                    if(has(h+s.substr(k)))hinges[h].push_back({s.substr(i,j-i),s.substr(j,k-j),s.substr(k)});
            }
        }
    }
    cout<<"hinges "<<hinges.size()<<endl;
    // For each H=P+U group possible U by (P,X,D,Y).
    unordered_map<string,vector<pair<Tri,string>>> many;
    using Six=array<string,6>;
    set<Six> singles;
    for(auto& entry:hinges){
        const auto& h=entry.first;
        for(size_t i=1;i<h.size();++i){
            auto p=h.substr(0,i),u=h.substr(i);
            auto& box=many[p];
            for(auto& r:entry.second){
                box.emplace_back(r,u);
                auto& [x,d,y]=r;
                if(!has(p+y))continue;
                for(auto j:middle(p,x)){
                    string ok=p.substr(j);
                    if(!has(ok+y)||!has(ok+u+y)||!has(ok+u+d+y))continue;
                    singles.insert({p.substr(0,j),x,p.substr(j+x.size()),u,d,y});
                }
            }
        }
    }
    cout<<"possible prefixes "<<many.size()<<" with one inserted branch and OK "<<singles.size()<<endl;
    map<string,long long> cnt;
    set<array<string,7>> small;
    for(auto& [p,vals]:many){
        if(vals.size()<2)continue;
        sort(vals.begin(),vals.end());
        for(size_t i=0;i<vals.size();i++)for(size_t j=i+1;j<vals.size() && vals[i].first==vals[j].first;j++){
            auto [x,d,y]=vals[i].first;
            auto e=vals[i].second,b=vals[j].second;
            assert(e!=b);
            ++cnt["independent"];
            bool plain=has(p+y);
            if(plain)++cnt["independent_y"];
            if(p.size()>=3)++cnt["length3"];
            if(plain && p.size()>=3)++cnt["length3_y"];
            auto cuts=middle(p,x);
            if(!cuts.empty())++cnt["internal"];
            if(plain&&!cuts.empty())++cnt["internal_y"];
            for(auto s:cuts){
                string q=p.substr(0,s),k=p.substr(s+x.size()),ok=x+k;
                ++cnt["split"];
                if(plain)++cnt["split_y"];
                if(set<string>{q,x,k,e,b,d,y}.size()==7){
                    ++cnt["unique"];if(plain)++cnt["unique_y"];
                }
                if(!has(ok+e+y)||!has(ok+e+d+y)||!has(ok+b+y)||!has(ok+b+d+y))continue;
                ++cnt["plusOK"];
                if(plain&&has(ok+y)){
                    ++cnt["plusOK_y"];
                    small.insert({q,x,k,e,b,d,y});
                    if(has(ok+e+x+d+y)&&has(ok+b+x+d+y))++cnt["plusOK_both"];
                }
            }
        }
    }
    for(auto& [k,v]:cnt)cout<<k<<" "<<v<<endl;
    ofstream sfile(argv[1]);
    for(auto& t:small){for(auto& x:t)sfile<<x<<' ';sfile<<'\n';}
    // Independent check with only QOK+EEODY, then force the 4 x 5 grid.
    // A word P+EY must determine E (likewise QOT+Y determines T).
    unordered_map<string,vector<string>> rest;
    for(auto& v:singles){
        rest[v[0]+v[1]+v[2]];rest[v[0]+v[1]];
    }
    for(const auto& z:dict)for(size_t i=2;i+1<z.size();i++){
        auto iter=rest.find(z.substr(0,i));
        if(iter!=rest.end())iter->second.push_back(z.substr(i));
    }
    set<Key> keys;long long ns=0,es=0;
    for(const auto& [q,o,k,b,d,y]:singles){
        string p=q+o+k,ok=o+k;
        vector<string> ev,tv;
        for(const string& z:rest.at(p))if(ends(z,y)&&z.size()>y.size()){
            string e=z.substr(0,z.size()-y.size());
            if(e!=b && has(p+e+d+y)&&has(ok+e+y)&&has(ok+e+d+y))ev.push_back(e);
        }
        if(ev.empty())continue;
        es+=ev.size();
        for(const string& z:rest.at(q+o))if(ends(z,y)&&z.size()>y.size()){
            string t=z.substr(0,z.size()-y.size());
            if(t==k)continue;
            string ot=o+t,r=q+ot;
            if(!has(ot+y)||!has(ot+b+y)||!has(ot+b+d+y)||!has(r+b+y)||!has(r+b+d+y))continue;
            ++ns;
            for(const auto& e:ev)if(has(ot+e+y)&&has(ot+e+d+y)&&has(r+e+y)&&has(r+e+d+y))
                keys.insert({q,o,k,t,e,b,d,y});
        }
    }
    ofstream out(argv[2]);
    for(auto& t:keys){for(auto& x:t)out<<x<<' ';out<<'\n';}
    cout<<"Epaths "<<es<<" Tpaths "<<ns<<" solutions "<<keys.size()<<endl;
}
