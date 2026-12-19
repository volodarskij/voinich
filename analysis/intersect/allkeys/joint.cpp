#define main screen_main
#include "screen.cpp"
#undef main
vector<Vec> extra;
Vec dictval;
vector<Letter> used;
Vec best,chosen;
int D;
vector<Vec> domains;
void dfs(int h){
    if(h>int(best.size()))best=chosen;
    if(h==D||int(best.size())==D)return;
    const Vec &w=extra[h];
    Vec known;
    for(int j=0;j<int(w.size());j++)if(dictval[w[j]])known.push_back(j);
    bool dynamic=!domains[h].empty()&&domains[h][0]<0;
    int a=known[0],b=known[1];
    const auto &list=dynamic?indexed(b-a)[dictval[w[a]]*width+dictval[w[b]]]:domains[h];
    for(int at:list){
        int p=dynamic?at-a:at;
        if(p<0||span[p]<int(w.size()))continue;
        bool ok=true;
        for(int j:known)if(s[p+j]!=dictval[w[j]]){ok=false;break;}
        if(!ok)continue;
        for(auto [z,l]:used)if(overlap(z,l,p,w.size())){ok=false;break;}
        if(!ok)continue;
        Vec fresh;
        for(int j=0;j<int(w.size());j++){
            if(!dictval[w[j]]){dictval[w[j]]=s[p+j];fresh.push_back(w[j]);}
            else if(dictval[w[j]]!=s[p+j]){ok=false;break;}
        }
        if(ok){
            used.push_back({p,w.size()});chosen.push_back(p);
            dfs(h+1);chosen.pop_back();used.pop_back();
        }
        for(int x:fresh)dictval[x]=0;
        if(int(best.size())==D)return;
    }
}
int main(int argc,char **argv){
    ios::sync_with_stdio(false);cin.tie(nullptr);
    ifstream input(argv[1],ios::binary|ios::ate);
    n=input.tellg()/4;assert(n>0 && sizeof(int)==4);
    s.resize(n); input.seekg(0); input.read((char*)s.data(),4*n);
    span.resize(n+1);for(int i=n-1;i>=0;i--)span[i]=s[i]?span[i+1]+1:0;
    width=*max_element(s.begin(),s.end())+1;
    lookup.resize(width);for(int i=0;i<n;i++)if(s[i])lookup[s[i]].push_back(i);
    int id, total, pass;
    auto read=[](Vec &v){int z;cin>>z;v.resize(z);for(int &x:v)cin>>x;};
    qs={{0,1,2}};
    while(cin>>id>>total>>pass>>D){
        rows.clear();rows.resize(3);extra.resize(D);
        for(auto &r:rows){read(r.eva);positions(r);}
        int top=0;
        for(auto &v:extra){read(v);top=max(top,*max_element(v.begin(),v.end()));}
        for(auto &r:rows)top=max(top,*max_element(r.eva.begin(),r.eva.end()));
        auto keys=solve(0);assert(keys.size()==size_t(total));
        for(int j=0;j<3;j++)filter(keys,qs[0],extra[j]);
        assert(keys.size()==size_t(pass));
        for(const auto&t:keys){
            dictval.assign(top+1,0);used.clear();chosen.clear();best.clear();
            for(int j=0;j<3;j++){
                auto &v=rows[j].eva;used.push_back({t[j],v.size()});
                for(int l=0;l<int(v.size());l++)dictval[v[l]]=s[t[j]+l];
            }
            domains.assign(D,Vec());
            for(int j=0;j<D;j++){
                auto &w=extra[j];Vec ix;
                for(int l=0;l<int(w.size());l++)if(dictval[w[l]])ix.push_back(l);
                if(ix.size()<3){domains[j].push_back(-1);continue;}
                int a=ix[0],b=ix[1];
                for(int l=1;l<int(ix.size());l++)if(w[ix[l]]!=w[a]){b=ix[l];break;}
                const Vec &where=indexed(b-a)[dictval[w[a]]*width+dictval[w[b]]];
                for(int at:where){
                    int p=at-a;if(p<0||span[p]<int(w.size()))continue;
                    bool ok=true;
                    for(int l:ix)if(s[p+l]!=dictval[w[l]]){ok=false;break;}
                    if(ok)domains[j].push_back(p);
                }
                if(domains[j].empty())break;
            }
            dfs(0);cout<<id<<" "<<best.size();
            for(int p:t)cout<<" "<<p;
            for(int p:best)cout<<" "<<p;
            cout<<"\n";
        }
        cout<<flush;
    }
}
