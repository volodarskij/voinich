// Inputs: a log-probability tensor and ciphertext triple counts. No test cases or key.
#include <algorithm>
#include <array>
#include <vector>
#include <random>
#include <numeric>
#include <iostream>
#include <iomanip>
#include <cmath>

constexpr int K=29, B=30;
using namespace std;
struct Tri { int a,b,c; double n; };
using Key=array<int,B>;
double p[B][B][B];
vector<Tri> all, terms[K][K];

double score(const vector<Tri>& t,const Key& m){
    double s=0;
    for(const auto& w:t) s+=w.n*p[m[w.a]][m[w.b]][m[w.c]];
    return s;
}

int main(){
    for(auto& x:p) for(auto& y:x) for(auto& z:y) if(!(cin>>z)) return 1;
    Tri t;
    double mass=0.;
    while(cin>>t.a>>t.b>>t.c>>t.n) {
        mass+=t.n;
        all.push_back(t);
        for(int i=0;i<K;++i)for(int j=0;j<i;++j){
            if(t.a==i || t.b==i || t.c==i || t.a==j || t.b==j || t.c==j)
                terms[i][j].push_back(t);
        }
    }
    mt19937 gen(61002);
    uniform_real_distribution<double> u(0.,1.);
    for(int rep=0;rep<24;++rep) {
        Key m, saved;
        iota(m.begin(),m.end(),0);
        shuffle(m.begin(),m.begin()+K,gen);
        double high=score(all,m), current=high;
        saved=m;
        int n=20000;
        const double ratio=pow(0.25/(mass*0.035),1./n);
        double T=mass*0.035;
        for(int step=0;step<n;++step, T*=ratio) {
            int i=gen()%K,j=gen()%(K-1);
            if(j>=i) ++j;
            if(i<j) swap(i,j);
            auto& affected=terms[i][j];
            double base=score(affected,m);
            swap(m[i],m[j]);
            double delta=score(affected,m)-base;
            if(delta>=0 || u(gen)<exp(delta/T)) {
                current+=delta;
                if(current>high) { high=current; saved=m; }
            } else swap(m[i],m[j]);
        }
        m=saved;
        bool improved=true;
        while(improved){
            improved=false;
            for(int i=0;i<K;++i)for(int j=0;j<i;++j){
                auto& affected=terms[i][j];
                double base=score(affected,m);
                swap(m[i],m[j]);
                if(score(affected,m)>base+1e-8) improved=true;
                else swap(m[i],m[j]);
            }
        }
        cout<<setprecision(16)<<score(all,m);
        for(int i=0;i<K;++i) cout<<" "<<m[i];
        cout<<endl;
    }
}
