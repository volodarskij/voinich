// Optimize training likelihood for surjective, many-to-one tables.
#include <bits/stdc++.h>
using namespace std;
constexpr int K=48, A=27;
using Key=array<int,K+1>;
struct LM {int letters; double logp[A*A*A];};
struct Row {int i,j,k,n;};
struct Text {
    vector<Row> touched[K], rows;
    int count[K]={};
    int N=0;
    void make(map<array<int,3>,int> &obs){
        for(auto [triple,n]:obs){
            auto [i,j,k]=triple;
            Row r{i,j,k,n};
            for(int x:set<int>{i,j,k}) if(x<K) touched[x].push_back(r);
            rows.push_back(r); count[k]+=n; N+=n;
        }
    }
};
struct Fit {
    const LM &lm;
    mt19937 g;
    double word(Row r, const Key &p){
        return r.n*lm.logp[(p[r.i]*A+p[r.j])*A+p[r.k]];
    }
    pair<double,Key> walk(const Text &t, Key p, int rounds, double start){
        int pop[A]={}, n[A]={};
        for(int i=0;i<K;i++){pop[p[i]]++;n[p[i]]+=t.count[i];}
        auto f=[&](int a,int b){return a*log2((a+.5*b)/(t.N+.5*K));};
        double val=0;
        for(int j=0;j<lm.letters;j++) val-=f(n[j],pop[j]);
        for(Row r:t.rows)val+=word(r,p);
        pair<double,Key> best{val,p};
        for(int iter=0;iter<rounds;iter++){
            int i=g()%K,j=g()%K;
            bool swap2=g()%3==0;
            int a=p[i],b=swap2?p[j]:int(g()%lm.letters);
            if(a==b||(!swap2&&pop[a]==1))continue;
            int m=t.count[i]-(swap2?t.count[j]:0), q=!swap2;
            Key pp=p; pp[i]=b; if(swap2) pp[j]=a;
            double diff=f(n[a],pop[a])+f(n[b],pop[b])-f(n[a]-m,pop[a]-q)-f(n[b]+m,pop[b]+q);
            for(Row r:t.touched[i]) diff+=word(r,pp)-word(r,p);
            if(swap2) for(Row r:t.touched[j]){
                if(i!=r.i&&i!=r.j&&i!=r.k) diff+=word(r,pp)-word(r,p);
            }
            if(diff>0 || diff>start*exp(-5.*iter/rounds)*log((g()+1.)/(g.max()+2.))){
                p=pp;val+=diff;
                pop[a]-=q;pop[b]+=q;n[a]-=m;n[b]+=m;
                if(val>best.first)best={val,p};
            }
        }
        return best;
    }
    pair<double,Key> solve(const Text &bi,const Text &tri){
        vector<pair<double,Key>> pre;
        for(int s=0;s<5;s++){
            Key p; p[K]=26;
            for(int i=0;i<K;i++)p[i]=i%lm.letters;
            shuffle(p.begin(),p.begin()+K,g);
            pre.push_back(walk(bi,p,10000,140));
        }
        sort(pre.rbegin(),pre.rend());
        auto a=walk(tri,pre[0].second,3600,30);
        auto b=walk(tri,pre[1].second,3600,60);
        auto best=max(a,b);
        return walk(tri,best.second,3000,3);
    }
};
int main(){
    int n;cin>>n;
    vector<LM> models(n);
    for(LM& m:models){cin>>m.letters;for(double& x:m.logp)cin>>x;}
    int id,num;
    while(cin>>id>>num){
        map<array<int,3>,int> c2,c3;
        for(int s=0;s<num;s++){
            int q,i=K,j=K,k;
            cin>>q;
            while(q--){cin>>k; c2[{K,j,k}]++;c3[{i,j,k}]++;i=j;j=k;}
        }
        Text bi,tri;bi.make(c2);tri.make(c3);
        vector<pair<double,Key>> out(n);
        #pragma omp parallel for num_threads(2) schedule(dynamic)
        for(int m=0;m<n;m++){
            Fit fit{models[m],mt19937(8261+100*id+m)};
            out[m]=fit.solve(bi,tri);
        }
        for(int m=0;m<n;m++){
            auto [score,p]=out[m];cout<<id<<" "<<m<<" "<<setprecision(14)<<score/tri.N;
            for(int i=0;i<K;i++)cout<<" "<<p[i];cout<<endl;
        }
    }
}
