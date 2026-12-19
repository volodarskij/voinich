// Exact joint search with variable one- and two-letter output.
// Independent generator (C++). Inputs are 10 arrays of EVA regions separated
// by '?'. No use of the Python alignments or their enumeration order.
#include <algorithm>
#include <array>
#include <cassert>
#include <cstdint>
#include <string>
#include <sstream>
#include <iostream>
#include <unordered_set>
#include <vector>
#include <cmath>
#include <chrono>
#include <omp.h>
using namespace std;
using U=uint64_t;
using Small=uint8_t;
#ifndef NINPUT
#define NINPUT 10
#endif
const int N=NINPUT, ALPH=64, MX=256;
int loc(char c){return int(c)-'A';}
struct Dict{
    int ix[1024]={};
    int next=0;
    string val[256];
    int id(string s){
        int k=s[0]-'a'+1;
        if(s.size()>1)k+=32*(s[1]-'a'+1);
        if(!ix[k]){assert(next<254);ix[k]=++next;val[next]=s;}
        return ix[k];
    }
};
struct Rule{
    Small n,from[12],to[12];
    string original;
};
struct Domain{
    vector<Rule> rules;
    int words, n;
    string label;
    vector<U> empty[ALPH];
    vector<U> allowed[ALPH][256];
    const U* table[ALPH][256];
    void build(const string& s,const string &w,Dict& dict){
        label=w;rules.clear();
        // Every partition of the target into unigrams and digrams.
        const int len=int(w.size());
        assert(len<=12);
        unordered_set<string> seen;
        for(int m=0;m<(1<<len);++m){
            if(m&(m<<1) || m&(1<<(len-1)))continue;
            Small vals[12];int k=0;
            for(int i=0;i<len;){int step=1+((m>>i)&1);vals[k++]=dict.id(w.substr(i,step));i+=step;}
            for(int i=0;i+k<=int(s.size());++i){
                #ifdef WHOLE
                if((i && s[i-1]!='?') || (i+k<(int)s.size() && s[i+k]!='?')) continue;
                #endif
                Rule r{};bool ok=true;Small tmp[ALPH]={};
                for(int z=0;z<k;++z){
                    if(s[i+z]=='?'){ok=false;break;}
                    int a=loc(s[i+z]);assert(a>=0 && a<ALPH);
                    if(tmp[a] && tmp[a]!=vals[z]){ok=false;break;}
                    if(!tmp[a]){r.from[r.n]=a;r.to[r.n++]=tmp[a]=vals[z];}
                }
                if(ok && seen.emplace((char*)tmp,ALPH).second){
                    r.original=s.substr(i,k);
                    rules.push_back(r);
                }
            }
        }
        n=int(rules.size());words=(n+63)/64;
        assert(words<=MX);
        for(int a=0;a<ALPH;a++)empty[a].assign(words,~U(0));
        for(int j=0;j<n;j++){
            auto& r=rules[j];
            for(int i=0;i<r.n;++i){
                int a=r.from[i],v=r.to[i];
                auto &vs=allowed[a][v];
                if(vs.empty())vs.assign(words,0);
                U bit=U(1)<<(j%64);
                empty[a][j/64]^=bit;vs[j/64]|=bit;
            }
        }
        for(int a=0;a<ALPH;a++)for(int v=0;v<256;v++){
            auto& vv=allowed[a][v];
            if(!vv.empty())for(int j=0;j<words;j++)vv[j]|=empty[a][j];
            table[a][v]=vv.empty()?empty[a].data():vv.data();
        }
    }
};
struct Bits {
    int cnt,non;
    int idx[MX];
    U bits[MX];
    void full(int n){
        cnt=n;non=(n+63)/64;
        for(int i=0;i<non;i++){idx[i]=i;bits[i]=~U(0);}
        if(n%64)bits[non-1]=(U(1)<<(n%64))-1;
    }
    void merge(const Bits& parent,const U* ptr){
        int nz=0,total=0;
        for(int p=0;p<parent.non;p++){
            int i=parent.idx[p];
            auto mask=ptr[i]&parent.bits[p];
            if(mask){idx[nz]=i;bits[nz++]=mask;total+=__builtin_popcountll(mask);}
        }
        non=nz;cnt=total;
    }
};
struct Search{
    #ifdef ALLKEYS
    unordered_set<string> keys;
    void record(){
        Small values[ALPH]={};
        for(int i=0;i<N;i++){
            const auto &r=bank[i]->rules[choice[i]];
            for(int j=0;j<r.n;j++){
                int c=r.from[j];assert(!values[c]||values[c]==r.to[j]);values[c]=r.to[j];
            }
        }
        keys.emplace((char*)values,ALPH);
    }
    void dump(ostringstream& out,const Dict& dict){
        vector<string> values(keys.begin(),keys.end());
        sort(values.begin(),values.end());bool first=true;
        for(auto& row:values){
            if(!first)out<<'|';first=false;
            for(int a=0;a<ALPH;a++)if(row[a])out<<char(a+'A')<<'='<<dict.val[(Small)row[a]]<<' ';
        }
    }
    #endif
    const Domain* bank[N];
    double weight[N];
    vector<U> edges[N][N];
    Bits masks[N+1][N];
    int choice[N],first[N]; U visits=0,sol=0;
    void init(const Domain* pool,const string& order){
        for(int i=0;i<N;i++){
            bank[i]=pool+i*N+order[i]-'0';
            masks[0][i].full(bank[i]->n);
            weight[i]=1.0/pow(bank[i]->label.size(),4);
        }
        for(int i=0;i<N;i++){
            for(int j=0;j<N;j++){
                if(i==j)continue;
                auto& src=*bank[i];auto& dst=*bank[j];
                int nw=dst.words;
                if(!src.n||!dst.n)continue;
                auto& buf=edges[i][j];buf.resize(size_t(src.n)*nw);
                for(int x=0;x<src.n;x++){
                    auto &r=src.rules[x];U* row=buf.data()+size_t(x)*nw;
                    const U* p[12];
                    for(int b=0;b<r.n;b++)p[b]=dst.table[r.from[b]][r.to[b]];
                    for(int z=0;z<nw;z++)row[z]=p[0][z];
                    for(int b=1;b<r.n;b++){
                        const U* ptr=p[b];
                        for(int z=0;z<nw;z++)row[z]&=ptr[z];
                    }
                }
            }
        }
    }
    void dfs(int depth,unsigned rem){
        ++visits;
        auto* cur=masks[depth];auto* nxt=masks[depth+1];
        int i=__builtin_ctz(rem);double best=cur[i].cnt*weight[i];
        for(unsigned k=rem&(rem-1);k;k&=k-1){
            int j=__builtin_ctz(k);
            if(cur[j].cnt*weight[j]<best){best=cur[j].cnt*weight[j];i=j;}
        }
        auto& bits=cur[i];
        rem^=(1U<<i);
        if(!rem){
            if(!sol && bits.cnt){
                choice[i]=64*bits.idx[0]+__builtin_ctzll(bits.bits[0]);copy(choice,choice+N,first);
            }
            #ifdef ALLKEYS
            for(int k=0;k<bits.non;k++)for(U v=bits.bits[k];v;v&=v-1){
                choice[i]=bits.idx[k]*64+__builtin_ctzll(v);record();
            }
            #endif
            sol+=bits.cnt;return;
        }
        int todo[N],m=0;
        for(unsigned k=rem;k;k&=k-1){
            int j=__builtin_ctz(k);
            // Small columns often lead to a contradiction.
            int t=m++;
            while(t && cur[todo[t-1]].cnt>cur[j].cnt){todo[t]=todo[t-1];--t;}
            todo[t]=j;
        }
        for(int r=0;r<bits.non;r++){
            int base=bits.idx[r]*64;
            for(U v=bits.bits[r];v;v&=v-1){
                int x=base+__builtin_ctzll(v),h=0;
                for(;h<m;h++){
                    int j=todo[h];int stride=bank[j]->words;
                    nxt[j].merge(cur[j],edges[i][j].data()+x*stride);
                    if(!nxt[j].cnt)break;
                }
                if(h==m){choice[i]=x;dfs(depth+1,rem);}
            }
        }
    }
    string witness(const Dict &dict){
        if(!sol)return "";
        string ans;Small values[ALPH]={};
        for(int i=0;i<N;i++){
            auto &r=bank[i]->rules[first[i]];if(i)ans+=" ";ans+=r.original;
            for(int j=0;j<r.n;j++){
                int c=r.from[j];assert(!values[c]||values[c]==r.to[j]);
                values[c]=r.to[j];
            }
            string plain;for(char c:r.original)plain+=dict.val[values[loc(c)]];
            assert(plain==bank[i]->label);
        }
        ans+='|';
        for(int c=0;c<ALPH;c++)if(values[c]){ans+=char('A'+c);ans+='=';ans+=dict.val[values[c]];ans+=' ';}
        return ans;
    }
};
int main(){
    ios::sync_with_stdio(false);cin.tie(nullptr);
    int count;cin>>count;
    vector<string> order(count);for(auto &r:order)cin>>r;
    string ed,g,b,list;cout<<"ed\tunits\tdirection\tlist\ttrial\torder\ttuples\tvisited\twitness\n";
    while(cin>>ed>>g>>b>>list){
        double start=omp_get_wtime();
        auto pool=new Domain[N*N];Dict dict;
        string words[N],signals[N];for(auto &w:words)cin>>w;for(auto &s:signals)cin>>s;
        for(int i=0;i<N;i++)for(int j=0;j<N;j++){
            #ifdef IDENTITY_ONLY
            if (i!=j) continue;
            #endif
            pool[i*N+j].build(signals[j],words[i],dict);
        }
        vector<string> lines(count);int pos=0;
        #pragma omp parallel for schedule(dynamic,1) reduction(+:pos)
        for(int t=0;t<count;t++){
            #ifdef IDENTITY_ONLY
            for(int i=0; i<N; ++i)assert(order[t][i] == '0'+i);
            #endif
            auto job=new Search;
            job->init(pool,order[t]);job->dfs(0,(1<<N)-1);
            ostringstream s;
            s<<ed<<'\t'<<g<<'\t'<<b<<'\t'<<list<<'\t'<<t<<'\t'<<order[t]<<'\t'<<job->sol<<'\t'<<job->visits<<'\t'<<job->witness(dict);
            #ifdef ALLKEYS
            s<<'\t';job->dump(s,dict);
            #endif
            s<<'\n';
            if(job->sol)pos++;
            if(t==0 || t==9 || t==49)cerr<<ed<<" "<<g<<" "<<b<<" "<<list<<" @"<<t<<" "<<job->sol<<" "<<job->visits<<" t="<<omp_get_wtime()-start<<endl;
            lines[t]=s.str();delete job;
        }
        for(auto&r:lines)cout<<r;
        cout.flush();
        cerr<<ed<<" "<<g<<" "<<b<<" "<<list<<" found "<<pos<<" / "<<count<<", time "<<omp_get_wtime()-start<<endl;
        delete[] pool;
    }
    return 0;
}
