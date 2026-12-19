// Fit permutation to empirical trigrams. Keep split labels outside training.
#include <cstdint>
#include <array>
#include <vector>
#include <algorithm>
#include <random>
#include <cmath>
#include <fstream>
#include <iostream>
#include <iomanip>
#include <numeric>
#include <sstream>
#include <cstring>
#include <omp.h>
using namespace std;
using Symbol=uint8_t;
using Key=array<int,24>;
using Seq=vector<Symbol>;
struct Model{
    int k;vector<double> freq,tri;vector<float> penta,noise;
    void load(istream &f){
        f.read((char*)&k,4);
        if(k<4||k>22)throw logic_error("unknown alphabet");
        freq.resize(k);tri.resize(k*k*k);penta.resize(k*k*k*k*k);
        f.read((char*)freq.data(),k*8);f.read((char*)tri.data(),tri.size()*8);
        f.read((char*)penta.data(),penta.size()*4);
        if(!f)throw logic_error("short model");
    }
};
struct Node{int a,b,c,n;unsigned int mask;};
struct Score {
    const Model &m;int k;
    vector<Node> nodes, touched[24];
    array<int,24> freq{};
    double mass=0;
    Score(const Seq &s,const Model &model):m(model),k(model.k){
        vector<int> counts(k*k*k);
        int a=-1,b=-1;
        for(int c:s){
            if(c>=k){a=b=-1;continue;}
            freq[c]++;
            if(a>=0){counts[(a*k+b)*k+c]++;mass++;}
            a=b;b=c;
        }
        for(int a=0;a<k;a++)for(int b=0;b<k;b++)for(int c=0;c<k;c++){
            int n=counts[(a*k+b)*k+c];if(!n)continue;
            Node v{a,b,c,n,(1u<<a)|(1u<<b)|(1u<<c)};
            nodes.push_back(v);
            touched[a].push_back(v);
            if(a!=b)touched[b].push_back(v);
            if(c!=a&&c!=b)touched[c].push_back(v);
        }
    }
    inline double value(const Key &key,const Node &t)const{
        return m.tri[(key[t.a]*k+key[t.b])*k+key[t.c]];
    }
    double weight(const Key &key)const{
        double q=0;for(auto &u:nodes)q+=u.n*value(key,u);
        return q;
    }
    double delta(const Key &before,const Key &after,int i,int j)const{
        double q=0;
        for(auto &u:touched[i])q+=u.n*(value(after,u)-value(before,u));
        unsigned int filter=1u<<i;
        for(auto &u:touched[j])if(!(filter&u.mask))q+=u.n*(value(after,u)-value(before,u));
        return q;
    }
    Key fit(mt19937 &rng,int rounds,int repeats)const{
        uniform_real_distribution<double> u(0,1);
        Key best{},init{},rank{},freqrank{};
        iota(rank.begin(),rank.end(),0);freqrank=rank;
        stable_sort(rank.begin(),rank.begin()+k,[&](int a,int b){return freq[a]>freq[b];});
        stable_sort(freqrank.begin(),freqrank.begin()+k,[&](int a,int b){return m.freq[a]>m.freq[b];});
        for(int i=0;i<k;i++)init[rank[i]]=freqrank[i];
        double bestval=-1e30;
        for(int r=0;r<repeats;r++){
            Key key=init;bool from_rank=(r%3==0);
            if(!from_rank)shuffle(key.begin(),key.begin()+k,rng);
            double current=weight(key),hi=current;
            Key saved=key;
            double temp=mass*(from_rank?0.008:0.034);
            double ratio=pow(max(0.000001*mass,0.07)/temp,1./rounds);
            if(mass<=0)return key;
            for(int t=0;t<rounds;t++,temp*=ratio){
                int i=rng()%k,j=rng()%(k-1);if(j>=i)j++;
                if(freq[i]+freq[j]==0)continue;
                Key next=key;swap(next[i],next[j]);
                const double change=delta(key,next,i,j);
                if(change>=0||u(rng)<exp(change/temp)){
                    current+=change;key=next;
                    if(current>hi){hi=current;saved=key;}
                }
            }
            key=saved;
            for(int iter=0;iter<20;iter++){
                double gain=1e-8;int bi=-1,bj=-1;
                for(int i=1;i<k;i++)for(int j=0;j<i;j++){
                    if(!freq[i]&&!freq[j])continue;
                    Key next=key;swap(next[i],next[j]);
                    double change=delta(key,next,i,j);
                    if(change>gain){gain=change;bi=i;bj=j;}
                }
                if(bi<0)break;
                swap(key[bi],key[bj]);hi+=gain;
            }
            if(abs(hi-weight(key))>1e-6*max(1.,mass))throw logic_error("delta mismatch");
            if(hi>bestval){bestval=hi;best=key;}
        }
        return best;
    }
    struct Quality{int n=0,fresh=0;double gain=-100,entropy=0,distorted=-100;};
    Quality score5(const Seq &s,const Key &key)const{
        int pos=0,steps=0,mask=k*k*k*k;
        double score=0,score2=0;Quality t;
        int hist[24]={};
        for(int c:s){
            if(c>=k){pos=0;steps=0;continue;}
            pos=(pos%mask)*k+key[c];
            if(++steps<5)continue;
            score+=m.penta[pos];score2+=m.noise[pos];hist[c]++;t.n++;
            if(!freq[c])t.fresh++;
        }
        if(!t.n)return t;
        for(int z:hist)if(z)t.entropy-=z*log2(z/double(t.n))/t.n;
        t.gain=t.entropy+score/t.n;t.distorted=t.entropy+score2/t.n;return t;
    }
};
struct Input{uint32_t id,seed,k,lt,lv,modelmask;Seq train,test;};
int main(int argc,char**argv){
    ios::sync_with_stdio(false);cin.tie(nullptr);
    if(argc!=6)return 2;
    ifstream f(argv[1],ios::binary);
    uint32_t n=0;f.read((char*)&n,4);
    if(n==0||n>10)return 3;
    vector<Model> models(n);for(auto &m:models)m.load(f);
    ifstream extra(argv[5],ios::binary);
    for(auto &m:models){
        m.noise.resize(m.penta.size());
        extra.read((char*)m.noise.data(),m.noise.size()*4);
        if(!extra)return 7;
    }
    int rounds=atoi(argv[2]),repeats=atoi(argv[3]),threads=atoi(argv[4]);
    if(!rounds||!repeats||!threads)return 4;
    for(;;){
        vector<Input> batch;
        for(int j=0;j<20;j++){
            Input a{};
            if(!cin.read((char*)&a.id,4))break;
            cin.read((char*)&a.seed,4);cin.read((char*)&a.k,4);
            cin.read((char*)&a.lt,4);cin.read((char*)&a.lv,4);cin.read((char*)&a.modelmask,4);
            if(a.k>22||a.lt>2000000||a.lv>2000000)return 5;
            a.train.resize(a.lt);a.test.resize(a.lv);
            cin.read((char*)a.train.data(),a.lt);cin.read((char*)a.test.data(),a.lv);
            if(!cin)return 6;
            batch.push_back(move(a));
        }
        if(batch.empty())break;
        vector<string> output(batch.size());
        #pragma omp parallel for schedule(dynamic,1) num_threads(threads)
        for(unsigned j=0;j<batch.size();j++){
            auto &a=batch[j];
            ostringstream buf;
            buf<<fixed<<setprecision(8);
            for(int dir:{1,-1}){
                if(dir<0){reverse(a.train.begin(),a.train.end());reverse(a.test.begin(),a.test.end());}
                for(unsigned mi=0;mi<n;mi++){
                    auto &m=models[mi];if(m.k<(int)a.k||!(a.modelmask&(1u<<mi)))continue;
                    mt19937 rng(a.seed^(mi*232577u)^(dir<0?55227u:0u));
                    Score score(a.train,m);
                    Key key=score.fit(rng,rounds,repeats);
                    auto quality=score.score5(a.train,key);auto test=score.score5(a.test,key);
                    buf<<a.id<<' '<<mi<<' '<<dir<<' ';
                    for(unsigned int i=0;i<a.k;i++)buf<<char('a'+key[i]);
                    buf<<' '<<quality.n<<' '<<quality.gain<<' '<<test.n<<' '<<test.gain<<' '<<test.entropy<<' '<<test.fresh<<' '<<quality.distorted<<' '<<test.distorted<<'\n';
                }
            }
            output[j]=buf.str();
        }
        for(auto &o:output)cout<<o;
        cout.flush();
    }
}
