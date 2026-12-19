// Tolerant parameterized local alignment. Commands take query file, reference file,
// then seed width and target lengths at budgets 0 to 3. Strings are 7-bit ASCII.
#include <cstdint>
#include <cstdlib>
#include <cassert>
#include <vector>
#include <array>
#include <string>
#include <algorithm>
#include <iostream>
#include <fstream>
using namespace std;
using Map=array<unsigned char,128>;
using U=uint64_t;
struct Record{U code;int id,index,next;};
struct Edge{int length=0,from=0,to=0;string ops;};
struct Alignment {
    Map a{},b{};
    int k=14;
    int limits[4]={35,35,59,59};
    const int cap=180;
    int q0,r0,qn,rn;
    const char *q,*r;
    Edge best[4];
    int boundR[4],boundL[4];
    string leftops,rightops;
    bool seed(){
        for(int i=0;i<k;++i){
            auto x=(int)q[q0+i],y=(int)r[r0+i];
            if((a[x]&&a[x]!=y)||(b[y]&&b[y]!=x))return false;
            a[x]=y;b[y]=x;
        }
        return true;
    }
    template<int D>
    void bounds(int z[4]){
        // An optimistic bound: all unassigned signs may be re-assigned at each use.
        int maxs=min(cap,D<0?q0:qn-q0-k),maxt=min(cap,D<0?r0:rn-r0-k);
        int prior[188],curr[188];int *p=prior,*w=curr;
        for(int i=0;i<=min(3,maxs);++i)p[i]=i;
        for(int e=0;e<=3;e++)z[e]=0;
        for(int j=1;j<=maxt&&j<=maxs+3;++j){
            int base=max(0,j-3),top=min(maxs,j+3),minimum=4;
            int y=(int)r[D<0?r0-j:r0+k+j-1];
            for(int i=base;i<=top;i++){
                int score=4;
                if(i==0)score=j;
                else{
                    int x=(int)q[D<0?q0-i:q0+k+i-1];
                    int bad=(a[x]&&a[x]!=y)||(b[y]&&b[y]!=x);
                    score=p[i-1]+bad;
                    if(i<j+3)score=min(score,p[i]+1);
                    if(i>base)score=min(score,w[i-1]+1);
                }
                w[i]=score;minimum=min(minimum,score);
            }
            if(minimum>3)break;
            for(int d=minimum;d<=3;d++)z[d]=j;
            swap(p,w);
        }
    }
    bool promising()const {
        for(int er=0;er<=3;++er)for(int el=0;el+er<=3;++el)
            if(k+boundL[el]+boundR[er]>=limits[el+er])return true;
        return false;
    }
    template<int D>
    void visit(int i,int j,int cost,int x0,int y0){
        if constexpr (D<0){
            bool ok=false;
            for(int m=cost;m<=3;++m)if(k+r0-j+boundR[m-cost]>=max(limits[m],best[m].length+1))ok=true;
            if(ok)visit<1>(q0+k,r0+k,cost,i,j);
        }else{
            int n=j-y0;
            if(n>=limits[cost] && n>best[cost].length) {
                best[cost]={n,x0,y0,string(leftops.rbegin(),leftops.rend())+string(k,'=')+rightops};
            }
            if(n>=cap)return;
            if(j==rn)return;
        }
        if constexpr (D<0){if(j==0 || r0-j+k>=cap)return;}
        auto& ops=(D<0?leftops:rightops);
        bool hasx=(D<0?i>0:i<qn);
        int y=(int)r[D<0?j-1:j];
        int x=hasx?(int)q[D<0?i-1:i]:0;
        bool fits=hasx&&((!a[x]&&!b[y])||a[x]==y);
        if(fits){
            bool fresh=!a[x];
            if(fresh){a[x]=y;b[y]=x;}
            ops.push_back('=');
            visit<D>(i+D,j+D,cost,x0,y0);
            ops.pop_back();
            if(fresh){a[x]=0;b[y]=0;}
        }
        if(cost>=3)return;
        if(hasx){
            // Even apparent matches can be scribal errors.
            ops.push_back('X');visit<D>(i+D,j+D,cost+1,x0,y0);ops.pop_back();
            ops.push_back('-');visit<D>(i+D,j,cost+1,x0,y0);ops.pop_back();
        }
        ops.push_back('+');visit<D>(i,j+D,cost+1,x0,y0);ops.pop_back();
    }
    void reset(){a.fill(0);b.fill(0);for(auto& x:best)x.length=0;leftops.clear();rightops.clear();}
};
U fingerprint(const char *s,int k){
    uint8_t last[128]{};U u=0;
    for(int i=0;i<k;i++){auto x=(int)s[i];u=u*16+last[x];last[x]=i+1;}
    return u;
}
int main(int argc,char** argv){
    ios::sync_with_stdio(false);cin.tie(nullptr);
    if(argc!=8)return 1;
    Alignment calc;
    int k=calc.k=atoi(argv[3]);
    if(k<1||k>16)return 2;
    for(int d=0;d<4;++d)calc.limits[d]=atoi(argv[4+d]);
    ifstream fq(argv[1]),fr(argv[2]);
    if(!fq||!fr)return 3;
    vector<string> Q;string s;uint64_t total=0;
    while(getline(fq,s)){Q.push_back(s);if((int)s.size()>=k)total+=s.size()-k+1;}
    int bits=8;while(total*1.35>(1ull<<bits))++bits;
    auto bucket=[bits](U val){return int((val*0x9E3779B185EBCA87ull)>>(64-bits));};
    vector<int> h(1ull<<bits,-1);vector<Record> descriptors;descriptors.reserve(total);
    for(int id=0;id<(int)Q.size();id++)
        for(int i=0;i+k<=(int)Q[id].size();i++){
            U code=fingerprint(Q[id].data()+i,k);auto &ptr=h[bucket(code)];
            descriptors.push_back({code,id,i,ptr});ptr=descriptors.size()-1;
        }
    uint64_t count=0,candidate=0,read=0,results=0;int b=-1;
    while(getline(fr,s)){
        ++b;calc.rn=s.size();calc.r=s.data();
        for(int i=0;i+k<=(int)s.size();i++){
            read++;
            U m=fingerprint(s.data()+i,k);
            for(int t=h[bucket(m)];t!=-1;t=descriptors[t].next){
                auto &rec=descriptors[t];if(rec.code!=m)continue;
                calc.q=Q[rec.id].data();calc.qn=Q[rec.id].size();
                calc.q0=rec.index;calc.r0=i;calc.reset();
                if(!calc.seed())return 4;
                count++;calc.bounds<-1>(calc.boundL);calc.bounds<1>(calc.boundR);
                if(!calc.promising())continue;
                candidate++;calc.visit<-1>(rec.index,i,0,0,0);
                int top=0;
                for(int d=0;d<=3;++d){
                    auto &z=calc.best[d];if(z.length<=top)continue;
                    top=z.length;results++;
                    cout<<rec.id<<' '<<b<<' '<<rec.index<<' '<<i<<' '<<z.from<<' '<<z.to<<' '<<d<<' '<<z.length<<' '<<z.ops<<'\n';
                }
            }
        }
    }
    cerr<<"q_windows "<<total<<" source_windows "<<read<<" pairs "<<count<<" upper "<<candidate<<" results "<<results<<'\n';
}
