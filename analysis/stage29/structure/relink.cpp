// Compiled by study.py. One call per panel. No data read or written here.
#include <algorithm>
#include <cstdint>
#include <random>
#include <vector>
#include <map>
using namespace std;
using Groups=vector<vector<int>>;
Groups group(const vector<int>& where,const vector<int>& keys) {
    map<int,vector<int>> m;
    for(int i:where) m[keys[i]].push_back(i);
    Groups g;
    for(auto &z:m) if(z.second.size()>1) g.push_back(z.second);
    return g;
}
// Word IDs local to panel. d=0 exact, 1 edit, 2+ different.
// The second bit of a one-edit code marks internal substitutions.
extern "C" long long evaluate(int n,int V,int *id,int *first,int *last,int *len,
                            unsigned char *d,int *span,int mode,int draws,
                            unsigned seed,int64_t *stats) {
  mt19937 gen(seed);
  long long attempts=0;
  for (int b=0,e=0;b<n;b=e) {
    // mode 0: panel Markov, mode 1: each line's bag + edge inventory
    e=(mode?b+span[b]:n);
    vector<int> orig(e-b,-1),src(e-b),tgt(e-b),si,ti,roots;
    for(int s=b;s<e;s+=span[s]) {
        roots.push_back(s-b);
        for(int i=s;i<s+span[s]-1;i++) {
            orig[i-b]=i-b+1;
            if(mode||i>s) {
               si.push_back(i-b);
               src[i-b]=mode?last[id[i]]:id[i];
            }
            if(mode) {
               ti.push_back(i-b);
               tgt[i-b]=first[id[i+1]];
            }
        }
    }
    auto incoming=group(ti,tgt), outgoing=group(si,src);
    vector<int> out;
    for(int r=0;r<=draws;r++) {
        out=orig;
        if(r && (!incoming.empty()||!outgoing.empty())) {
            int tries=0;
            while(true) {
                if(++tries>100000) return -1;
                attempts++;
                out=orig;
                // Shuffle destinations, then sources. Reject any detached cycle.
                for(auto *gg:{&incoming,&outgoing})
                    for(auto &g:*gg) for(int j=(int)g.size()-1;j>0;j--)
                        swap(out[g[j]],out[g[uniform_int_distribution<int>(0,j)(gen)]]);
                int visited=0;
                for(int s:roots) for(int i=s;i!=-1;i=out[i]) ++visited;
                if(visited==e-b) break;
            }
        }
        int64_t *z=stats+10*r;
        for(int i=0;i<e-b;i++) {
            int j=out[i];
            if(j<0) continue;
            int a=id[b+i], c=id[b+j];
            if(len[a]>=3 && len[c]>=3) {
                int da=d[a*V+c];
                if(da) { z[6]++; z[7]+=(da&1); z[8]+=(da==3); }
                else z[9]++;
            }
            if(out[j]<0) continue;
            int x=id[b+i], y=id[b+j], w=id[b+out[j]];
            if(len[x]<3||len[w]<3) continue;
            int dx=d[x*V+w];
            if(dx) {z[4]++; z[5]+=(dx&1);}
            if(d[x*V+y]!=2 || d[y*V+w]!=2) continue;
            if(!dx) {z[3]++;continue;}
            z[0]++; z[1]+=(dx&1); z[2]+=(dx==3);
        }
    }
  }
  return attempts;
}
