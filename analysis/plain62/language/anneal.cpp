// Fixed 19-letter substitution. Input contains only training trigrams, never the key.
#include <algorithm>
#include <array>
#include <random>
#include <numeric>
#include <iostream>
#include <iomanip>
#include <cmath>
#include <vector>

constexpr int K=19;
using namespace std;
struct Tri { int a,b,c; double n; };
using Key=array<int,K>;
double p[K][K][K];
vector<Tri> all, terms[K][K];

double score(const vector<Tri>& t,const Key& m){
    double s=0;
    for(const auto& w:t) s+=w.n*p[m[w.a]][m[w.b]][m[w.c]];
    return s;
}

int main(){
    ios::sync_with_stdio(false);cin.tie(nullptr);
    for(auto& x:p) for(auto& y:x) for(auto& z:y) if(!(cin>>z)) return 1;
    Tri t;
    double mass=0.;
    std::array<double,K> freq{},prior{};
    while(cin>>t.a>>t.b>>t.c>>t.n) {
        mass+=t.n;
        freq[t.c]+=t.n;
        all.push_back(t);
        for(int i=0;i<K;++i)for(int j=0;j<i;++j){
            if(t.a==i || t.b==i || t.c==i || t.a==j || t.b==j || t.c==j)
                terms[i][j].push_back(t);
        }
    }
    mt19937 gen(62002);
    uniform_real_distribution<double> u(0.,1.);
    double highest=-1e30;
    Key best;
    for(int rep=0;rep<5;++rep) {
        Key m, saved;
        iota(m.begin(),m.end(),0);
        shuffle(m.begin(),m.end(),gen);
        double high=score(all,m), current=high;
        saved=m;
        int n=4000;
        const double ratio=pow(0.00005/0.025,1./n);
        double T=mass*0.025;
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
        double s=score(all,m);
        if(s>highest){best=m;highest=s;}
    }
    cout<<setprecision(16)<<highest;
    for(int i=0;i<K;++i) cout<<" "<<best[i];
    cout<<endl;
}
