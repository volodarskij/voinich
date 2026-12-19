#define IDENTITY_ONLY
#define ALLKEYS
#define main count_by_permutation
#include "fit.cpp"
#undef main
#include <set>
struct Output{
    size_t n=0;
    string fixed;
    void add(const string& s){
        if(!n++)fixed=s;
        else for(int i=0;i<ALPH;i++)if(s[i]!=fixed[i])fixed[i]=0;
    }
    void dump(Dict& d){
        cout<<'\t'<<n<<'\t';
        if(n)for(int i=0;i<ALPH;i++)if(fixed[i]){
            cout<<char(i+'A')<<'='<<d.val[(Small)fixed[i]]<<' ';
        }
    }
};
int main(){
    ios::sync_with_stdio(false);cin.tie(nullptr);
    string id,labels[N],inputs[N];set<char> target;
    for(string& w:labels){cin>>w;target.insert(w.begin(),w.end());}
    while(cin>>id){
        auto pool=new Domain[N*N];Dict dict;
        for(int i=0;i<N;i++){cin>>inputs[i];pool[i*N+i].build(inputs[i],labels[i],dict);}
        auto job=new Search;job->init(pool,"0123456789");
        job->dfs(0,(1<<N)-1);
        Output levels[4];
        for(auto& row:job->keys){
            levels[0].add(row);
            bool seen[256]={},distinct=true,simple=true;
            size_t singles=0;
            for(Small c:row)if(c){
                if(seen[c]){distinct=false;break;}
                seen[c]=true;
                if(dict.val[c].size()==1)singles++;else simple=false;
            }
            if(!distinct)continue;
            levels[1].add(row);
            if(singles==target.size())levels[2].add(row);
            if(simple)levels[3].add(row);
        }
        cout<<id;
        for(auto& z:levels)z.dump(dict);
        cout<<'\n';cout.flush();delete job;delete[] pool;
    }
    return 0;
}
