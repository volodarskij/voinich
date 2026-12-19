// Same exhaustive enumeration as fit.cpp and same two panel checks as
// consensus.cpp, but keep the compact solutions in memory for one task only.
#define IDENTITY_ONLY
#define ALLKEYS
#define main count_by_permutation
#include "fit.cpp"
#undef main
#define main count_consensus
#include "consensus.cpp"
#undef main
int main(){
    ios::sync_with_stdio(false);cin.tie(nullptr);
    string id,labels[N],x,y;
    for(string& w:labels)cin>>w;
    while(cin>>id){
        auto pool=new Domain[N*N];Dict dict;
        for(int i=0;i<N;i++){cin>>x;pool[i*N+i].build(x,labels[i],dict);}
        cin>>x>>y;assert(cin.good());
        auto job=new Search;job->init(pool,"0123456789");
        job->dfs(0,(1<<N)-1);
        Summary a,b;Key current;
        vector<int> used;
        for(int j=0;j<N;j++)for(auto& r:pool[j*N+j].rules)
            for(int i=0;i<r.n;i++)used.push_back(r.from[i]);
        sort(used.begin(),used.end());
        used.erase(unique(used.begin(),used.end()),used.end());
        assert(used.empty() || (used.front()>=0 && used.back()<=('z'-'A')));
        for(const auto& row:job->keys){
            for(int i:used)current['A'+i]=dict.val[(Small)row[i]];
            a.add(current);
            if(found(x,labels[1],current) && found(y,labels[2],current))b.add(current);
        }
        cout<<id<<'\t';a.emit();cout<<'\t';b.emit();cout<<'\n';
        cout.flush();delete job;delete[] pool;
    }
    return 0;
}
