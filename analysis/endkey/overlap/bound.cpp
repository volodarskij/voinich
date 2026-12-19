// Necessary conditions for fitting a dictionary to the 234 distinct forms.
// Reads a word list and candidate A suffix sets from stdin. '#' denotes empty.
#include <algorithm>
#include <array>
#include <cassert>
#include <iomanip>
#include <iostream>
#include <map>
#include <numeric>
#include <set>
#include <string>
#include <unordered_map>
#include <vector>
using namespace std;
using V=vector<int>;
using Index=unordered_map<string,int>;
using Five=array<int,5>;
string readpart(){string x;cin>>x;return x=="#"?"":x;}
string fmt(const string& s){return s.empty()?"#":s;}
int id(Index& t,const string& s){return t.emplace(s,(int)t.size()).first->second;}
int findid(const Index& t,const string& s){auto i=t.find(s);return i==t.end()?-1:i->second;}
bool has(const V& v,int p){return binary_search(v.begin(),v.end(),p);}
bool member(const Five& a,int j){return find(a.begin(),a.end(),j)!=a.end();}
V common(const V& aa,const V& bb){
    const V &a=aa.size()<bb.size()?aa:bb,&b=aa.size()<bb.size()?bb:aa;
    V v;
    if(a.size()*10<b.size()){
        for(int p:a)if(has(b,p))v.push_back(p);
    }else set_intersection(a.begin(),a.end(),b.begin(),b.end(),back_inserter(v));
    return v;
}
struct Rel{int col,delta;bool shorten;};
struct Edge{int small,large,cost;};
struct Charge{int single,bundle;};
struct Candidate{Rel relation; vector<Charge> charges; V matches;};
const Charge zero={0,0};
// Choose 5 distinct ed roots. Two also get a complete eed row and one
// different root a complete e row. Each expansion includes Y exactly once.
// Unknown roots with base cost >=5 are replaced by virtual roots costing 5.
// Omitting some additional columns, or charging less, gives lower bounds.
int dp(const V& base,const vector<Charge>& b,const vector<Charge>& e={},const V& g={}){
    const int ne=e.empty()?0:1;
    int tab[6][3][2];
    for(auto& mat:tab)for(auto& r:mat)r[0]=r[1]=100;
    tab[0][0][0]=0;
    for(int i=0;i<=(int)base.size();++i){
        // At budget <=9 there can be at most one virtual root.
        bool virtual_root=i==(int)base.size();
        int cost=virtual_root?5:base[i]+(g.empty()?0:g[i]);
        Charge cb=virtual_root?zero:b[i],ce=virtual_root||!ne?zero:e[i];
        for(int k=min(i+1,5);k>=1;--k){
            for(int j=0;j<=min(2,k);++j)for(int h=0;h<=min(ne,k-j);++h){
                int v=tab[k-1][j][h]+cb.single+ce.single;
                if(j)v=min(v,tab[k-1][j-1][h]+cb.bundle+ce.single);
                if(h)v=min(v,tab[k-1][j][h-1]+cb.single+ce.bundle);
                tab[k][j][h]=min(tab[k][j][h],v+cost);
            }
        }
    }
    return tab[5][2][ne];
}
struct Run {
    int K;
    Index pi,si,xi;
    vector<string> stems,labels,xs;
    vector<V> masks,yr;
    vector<vector<Rel>> nested;
    vector<vector<pair<int,int>>> splits;
    vector<vector<Edge>> links;
    V support;
    vector<char> enabled;
    map<string,long long> stats;
    int examples=0;
    void prepare(){
        int n;cin>>n;
        for(int k=0;k<n;++k){
            string w=readpart();
            for(size_t j=0;j<=w.size();++j){
                int i=id(pi,w.substr(0,j)),h=id(si,w.substr(j));
                if(i==(int)stems.size())stems.push_back(w.substr(0,j));
                if(h==(int)labels.size()){labels.push_back(w.substr(j));masks.emplace_back();}
                masks[h].push_back(i);
            }
        }
        for(auto& v:masks){sort(v.begin(),v.end());assert(unique(v.begin(),v.end())==v.end());}
        nested.resize(labels.size());yr.resize(stems.size());
        for(int j=0;j<(int)labels.size();++j){
            if((int)masks[j].size()<14-K)continue;
            for(int p:masks[j])yr[p].push_back(j);
            const string& s=labels[j];
            for(size_t i=1;i<=s.size();++i){
                int h=findid(si,s.substr(i));
                if(h<0 || (int)masks[h].size()<14-K || (int)common(masks[h],masks[j]).size()<14-K)continue;
                int u=id(xi,s.substr(0,i));
                if(u==(int)xs.size())xs.push_back(s.substr(0,i));
                nested[h].push_back({j,u,false});
                nested[j].push_back({h,u,true});
            }
        }
        splits.resize(stems.size());support.resize(stems.size());
        links.resize(xs.size());enabled.resize(xs.size());
        for(int i=0;i<(int)stems.size();++i){
            const auto& p=stems[i];
            for(size_t t=0;t<p.size();++t){
                int u=findid(xi,p.substr(t));
                if(u!=-1)splits[i].push_back({u,pi.at(p.substr(0,t))});
            }
        }
    }
    Charge extension(int p,Rel r){
        const auto& x=xs[r.delta];const auto& a=stems[p];
        int single=!has(masks[r.col],p);
        int q=-1;
        if(!r.shorten)q=findid(pi,a+x);
        else if(a.size()>=x.size() && a.compare(a.size()-x.size(),x.size(),x)==0)
            q=findid(pi,a.substr(0,a.size()-x.size()));
        else return {single,50};
        int cost=q<0?5:5-support[q];
        assert(single<=cost);
        return {single,cost};
    }
    void complete(const Five& cols,int y,Rel d,const V& roots,const V& base,const Candidate& b,const Candidate& e){
        V covers=common(b.matches,e.matches);
        if((int)covers.size()<14-K)return;
        // The last E column is unrestricted. It must occur at least 14-K
        // times with all other E endings. Enumerate via the smallest row set.
        unordered_map<int,int> seen;
        for(int p:covers)for(int g:yr[p])++seen[g];
        for(const auto& entry:seen){
            int g=entry.first;
            if(entry.second<14-K || member(cols,g) || g==d.col || g==b.relation.col || g==e.relation.col)continue;
            V extra;
            for(int p:roots)extra.push_back(!has(masks[g],p));
            int low=dp(base,b.charges,e.charges,extra);
            if(low>K)continue;
            ++stats["fourExtra"];
            // Bound the *other* three shared rows and six E-only rows.
            // Among the nine other rows at least 9-(K-low) must have E
            // complete, and among three shared rows at least 3-(K-low)
            // must have A and E complete. Reuse of chosen stems is allowed here.
            int both=0;
            for(int i:covers)if(support[i]==5 && has(masks[g],i))++both;
            low+=max({0,3-both,9-entry.second});
            if(low>K)continue;
            ++stats["possible"];++stats["low"+to_string(low)];
            if(++examples<=250000){
                cout<<low;for(int u:cols)cout<<' '<<fmt(labels[u]);
                for(int u:{y,d.col,b.relation.col,e.relation.col,g})cout<<' '<<fmt(labels[u]);
                cout<<'\n';
            }
        }
    }
    void groups(const Five& cols,int y,Rel d,const vector<Edge>& links1,int low){
        V roots,base;
        for(auto w:links1){roots.push_back(d.shorten?w.large:w.small);base.push_back(w.cost);}
        V yd=common(masks[y],masks[d.col]);
        vector<Candidate> options;
        V two;
        for(auto r:nested[y]){
            if(r.col==d.col || member(cols,r.col))continue;
            V cover=common(yd,masks[r.col]);
            if((int)cover.size()<14-K)continue;
            vector<Charge> extra;
            for(int p:roots)extra.push_back(extension(p,r));
            // A lower bound from just the B triples. This can only drop
            // a viable candidate if both mandatory triples together cost too much.
            int best=5,next=5;
            for(size_t i=0;i<roots.size();++i){
                int v=base[i]+extra[i].bundle;
                if(v<best){next=best;best=v;}else next=min(next,v);
            }
            if(best+next<=K && dp(base,extra)<=K)two.push_back((int)options.size());
            if(best<=K)options.push_back({r,move(extra),move(cover)});
        }
        if(options.size()>=2)++stats["extra"];
        for(int j:two){
            const auto& b=options[j];
            ++stats["twoTriples"];
            for(const auto& e:options){
                if(b.relation.col==e.relation.col)continue;
                int v=dp(base,b.charges,e.charges);
                assert(v>=low);
                if(v>K)continue;
                ++stats["threeTriples"];
                complete(cols,y,d,roots,base,b,e);
            }
        }
    }
    void search(const Five& cols){
        ++stats["A"];V active,used;
        for(int s:cols)for(int i:masks[s])if(++support[i]==1)active.push_back(i);
        for(int i:active){
            for(auto [u,j]:splits[i]){
                int cost=10-support[i]-support[j];
                if(cost>=5)continue;
                if(links[u].empty())used.push_back(u);
                links[u].push_back({j,i,cost});
            }
        }
        for(int u:used){
            if(links[u].size()<4 && (int)links[u].size()*-5+25>K)continue;
            Five costs={5,5,5,5,5};
            for(auto a:links[u]){if(a.cost<costs[4]){costs[4]=a.cost;sort(costs.begin(),costs.end());}}
            int v=accumulate(costs.begin(),costs.end(),0);
            if(v>K)continue;
            enabled[u]=v+1;
            ++stats["links"];
        }
        for(int y:cols)for(auto d:nested[y]){
            int b=enabled[d.delta];
            if(b==0 || member(cols,d.col))continue;
            ++stats["yd"];
            groups(cols,y,d,links[d.delta],b-1);
        }
        for(int i:active)support[i]=0;
        for(int u:used){links[u].clear();enabled[u]=0;}
    }
    void solve(){
        cin>>K;assert(0<=K && K<=9);prepare();
        int n;cin>>n;
        for(int it=0;it<n;++it){
            Five a;for(auto& x:a)x=si.at(readpart());
            search(a);
        }
        stats.try_emplace("possible",0);
        for(auto& [key,v]:stats)cerr<<key<<"="<<v<<" ";
        cerr<<"\n";
    }
};
int main(){
    ios::sync_with_stdio(false);cin.tie(nullptr);
    Run().solve();
}
