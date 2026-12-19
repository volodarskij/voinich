// Recover a row/column substitution from visible counts alone.
#include <algorithm>
#include <array>
#include <cassert>
#include <cmath>
#include <fstream>
#include <iostream>
#include <iomanip>
#include <sstream>
#include <vector>
#include <numeric>
using namespace std;
using Table=array<int,70>;
struct View {
    int nr=0,nc=0,r[14],c[5],total=0;
    double x[14][5];
    float sig[18];
    View(const Table& a,int hide) {
        for(int i=0;i<14;i++) if(i!=hide) r[nr++]=i;
        for(int i=0;i<5;i++) if(14+i!=hide) c[nc++]=i;
        int rs[16]={},cs[16]={};
        for(int i=0;i<nr;i++) for(int j=0;j<nc;j++){
            int t=a[5*r[i]+c[j]]; total+=t;rs[i]+=t;cs[j]+=t;
        }
        for(int i=0;i<nr;i++) for(int j=0;j<nc;j++)
            x[i][j]=sqrt(a[5*r[i]+c[j]]/double(total));
        sort(rs,rs+14,greater<int>());
        sort(cs,cs+5,greater<int>());
        // Interleave the largest features for cheap strict lower bounds.
        int n=0;
        for(int i=0;i<nr;i++){
            sig[n++]=sqrt(rs[i]/double(total));
            if(i<nc)sig[n++]=sqrt(cs[i]/double(total));
        }
        assert(n==18);
    }
};
struct Sig {float s[18];};
struct Fit {
    int id=-1, other=-1;
    double dist=1e20;
    int rows[14]={},cols[5]={};
};
double match(int n,double m[14][14],int* out){
    double u[15]={},v[15]={};
    int p[15]={},way[15]={};
    for(int i=1;i<=n;i++){
        p[0]=i;
        int j0=0;
        double a[15];
        fill(a,a+15,1e20);
        bool in[15]={};
        do {
            in[j0]=true;
            int k=p[j0],j1=0;
            double d=1e20;
            for(int j=1;j<=n;j++) if(!in[j]){
                double t=m[k-1][j-1]-u[k]-v[j];
                if(t<a[j]){a[j]=t; way[j]=j0;}
                if(a[j]<d){d=a[j];j1=j;}
            }
            for(int j=0;j<=n;j++) {
                if(in[j]){u[p[j]]+=d;v[j]-=d;}
                else a[j]-=d;
            }
            j0=j1;
        } while(p[j0]!=0);
        do{int j1=way[j0];p[j0]=p[j1];j0=j1;}while(j0);
    }
    for(int j=1;j<=n;j++)out[p[j]-1]=j-1;
    return -v[0];
}
Fit solve(const Table& t,int hide,const vector<Table>& tables,const vector<Sig>& index){
    View query(t,hide);
    const int span=hide<14 ? 14:5;
    pair<float,int> nearest[9];
    fill(nearest,nearest+9,make_pair(1e20f,-1));
    for(int k=0;k<int(index.size());k++){
        const float* s=index[k].s;
        float d=0;
        for(int j=0;j<4;j++){float x=query.sig[j]-s[j];d+=x*x;}
        if(d>nearest[7].first)continue;
        for(int j=4;j<18;j++){float x=query.sig[j]-s[j];d+=x*x;}
        if(d<nearest[7].first){
            int i=7;
            while(i>0 && d<nearest[i-1].first){nearest[i]=nearest[i-1];--i;}
            nearest[i]={d,k};
        }
    }
    Fit fit;
    for(int z=0;z<8;z++){
        int id=nearest[z].second/span,other=nearest[z].second%span+(hide<14?0:14);
        View ref(tables[id],other);
        int perm[]={0,1,2,3,4};
        do{
            double m[14][14];
            for(int i=0;i<query.nr;i++)for(int k=0;k<ref.nr;k++){
                double v=0;
                for(int j=0;j<query.nc;j++){
                    double x=query.x[i][j]-ref.x[k][perm[j]];v+=x*x;
                }
                m[i][k]=v;
            }
            int map[14];
            double d=match(query.nr,m,map);
            if(d+1e-13<fit.dist){
                fit.dist=d;fit.id=id;fit.other=other;
                for(int i=0;i<query.nr;i++)fit.rows[query.r[i]]=ref.r[map[i]];
                for(int j=0;j<query.nc;j++)fit.cols[query.c[j]]=ref.c[perm[j]];
                if(hide<14)fit.rows[hide]=other;
                else fit.cols[hide-14]=other-14;
            }
        }while(next_permutation(perm,perm+query.nc));
    }
    return fit;
}
int main(int argc,char** argv){
    assert(argc==3);
    ifstream library(argv[1]),test(argv[2]);
    vector<Table> db,obs;
    vector<string> names;
    Table t;
    while(library>>t[0]){
        for(int i=1;i<70;i++){library>>t[i];assert(library);}
        db.push_back(t);
    }
    string name;
    while(test>>name){
        for(int& v:t){test>>v;assert(test);}
        obs.push_back(t);names.push_back(name);
    }
    assert(obs.size() && db.size()>=8);
    vector<Fit> fits(obs.size()*19);
    for(int a:{0,14}){
        int span=a?5:14;
        vector<Sig> index(db.size()*span);
        #pragma omp parallel for schedule(static)
        for(int k=0;k<int(db.size())*span;k++){
            View v(db[k/span],a+k%span);
            copy_n(v.sig,18,index[k].s);
        }
        #pragma omp parallel for schedule(dynamic)
        for(int k=0;k<int(obs.size())*span;k++){
            int i=k/span,h=a+k%span;
            fits[i*19+h]=solve(obs[i],h,db,index);
        }
    }
    for(size_t i=0;i<obs.size();i++)for(int h=0;h<19;h++){
        auto f=fits[i*19+h];
        cout<<names[i]<<' '<<h<<' '<<f.id<<' '<<f.other<<' '<<setprecision(15)<<f.dist;
        for(int x:f.rows)cout<<' '<<x;
        for(int x:f.cols)cout<<' '<<x;
        cout<<'\n';
    }
}
