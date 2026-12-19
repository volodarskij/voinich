// Full test of all positional keys. Hash hits and repeated unknowns checked directly.
#include "join.hpp"
using Places = vector<Triple>;
using Letter = pair<int,int>; // source row, position
struct Task {int id,count; vector<Vec> extra;};
vector<Task> tasks;
vector<Vec> lookup;
map<int,vector<Vec>> pairindex;
int width;
const vector<Vec>& indexed(int delta){
    auto [it,init]=pairindex.try_emplace(delta);
    if(init) {
        auto &idx=it->second;
        idx.resize(width*width);
        for(int p=0;p+delta<n;p++)if(span[p]>delta)
            idx[s[p]*width+s[p+delta]].push_back(p);
    }
    return it->second;
}
// Pre-index all windows satisfying the row's intrinsic equality constraints.
void filter(Places &keys, Triple q, const Vec &test){
    map<int,Letter> code;
    int len[3];
    for(int j=0;j<3;j++){
        const Vec &row=rows[q[j]].eva;
        len[j]=row.size();
        for(int h=0;h<len[j];h++)code[row[h]]={j,h};
    }
    Vec known;vector<Letter> ix;
    vector<Letter> repeat;
    int m=test.size();
    for(int h=0;h<m;h++){
        int j=find(test.begin(),test.begin()+h,test[h])-test.begin();
        if(j<h)repeat.push_back({j,h});
        else if(code.count(test[h])){known.push_back(h);ix.push_back(code[test[h]]);}
    }
    assert(!known.empty());
    auto eligible=[&](int p){
        if(p<0||span[p]<m)return false;
        for(auto [i,j]:repeat)if(s[p+i]!=s[p+j])return false;
        return true;
    };
    bool hashed=(keys.size()>=900 && known.size()>1);
    auto slot=[](u64 h,int mask){return (h^(h>>32))&mask;};
    Vec head,positions,link;
    int mask=0;const vector<Vec>* small=nullptr;
    if(hashed){
        // Most transfer lines have an equality. Index only valid windows.
        if(!repeat.empty()){
            int a=repeat[0].first, delta=repeat[0].second-a;
            auto [it,added]=gaps.try_emplace(delta);
            if(added)for(int j=0;j+delta<n;j++)if(s[j]&&s[j]==s[j+delta])it->second.push_back(j);
            for(int j:it->second)if(eligible(j-a))positions.push_back(j-a);
        } else {
            positions.reserve(n);
            for(int p=0;p<n;p++)if(eligible(p))positions.push_back(p);
        }
        unsigned size=8;
        while(size<positions.size()*2)size*=2;
        head.assign(size,-1);mask=size-1;
        link.resize(positions.size());
        for(int i=0;i<int(positions.size());i++){
            int &j=head[slot(sig(positions[i],known),mask)];
            link[i]=j;j=i;
        }
    } else if(known.size()>1)small=&indexed(known[1]-known[0]);
    Vec vals(known.size());
    auto passes=[&](const Triple &t){
        for(int h=0;h<int(known.size());h++)vals[h]=s[t[ix[h].first]+ix[h].second];
        auto check=[&](int p){
            if(!hashed&&!eligible(p))return false;
            for(int h=0;h<int(known.size());h++)if(s[p+known[h]]!=vals[h])return false;
            for(int h=0;h<3;h++)if(overlap(p,m,t[h],len[h]))return false;
            return true;
        };
        if(hashed){
            u64 h=1469598103934665603ULL;
            for(int val:vals)h=(h^val)*1099511628211ULL;
            for(int j=head[slot(h,mask)];j>=0;j=link[j])if(check(positions[j]))return true;
        }else{
            const Vec &candidates=small?(*small)[vals[0]*width+vals[1]]:lookup[vals[0]];
            for(int j:candidates)if(check(j-known[0]))return true;
        }
        return false;
    };
    size_t cnt=0;
    for(const Triple &key:keys)if(passes(key))keys[cnt++]=key;
    keys.resize(cnt);
}
int main(int argc,char **argv){
    assert(argc==2);ios::sync_with_stdio(false);cin.tie(nullptr);
    ifstream input(argv[1],ios::binary|ios::ate);
    n=input.tellg()/4;assert(n>0 && sizeof(int)==4);
    s.resize(n); input.seekg(0); input.read((char*)s.data(),4*n);
    span.resize(n+1);for(int i=n-1;i>=0;i--)span[i]=s[i]?span[i+1]+1:0;
    width=*max_element(s.begin(),s.end())+1;
    lookup.resize(width);for(int i=0;i<n;i++)if(s[i])lookup[s[i]].push_back(i);
    int m,k;cin>>m>>k;
    rows.resize(m);qs.resize(k);tasks.resize(k);
    auto read=[](Vec &v){int z;cin>>z;v.resize(z);for(int &x:v)cin>>x;};
    for(auto &r:rows){read(r.eva);positions(r);}
    for(auto &q:qs)for(auto &j:q)cin>>j;
    for(auto &t:tasks){int count;cin>>t.id>>t.count>>count;t.extra.resize(count);for(auto &e:t.extra)read(e);}
    assert(cin);
    for(int i=0;i<k;i++){
        auto &t=tasks[i];auto keys=solve(i);
        assert(int(keys.size())==t.count);
        cout<<t.id<<" "<<keys.size();
        Places last;int depth=0;
        for(const auto &test:t.extra){
            if(!keys.empty()){
                last.assign(keys.begin(),keys.begin()+min<size_t>(keys.size(),8));
                filter(keys,qs[i],test);
                if(!keys.empty())depth++;
            }
            cout<<" "<<keys.size();
        }
        if(!keys.empty())last=keys;
        cout<<" "<<depth;
        for(auto tr:last)for(int pos:tr)cout<<" "<<pos;
        cout<<"\n"<<flush;
    }
    return 0;
}
