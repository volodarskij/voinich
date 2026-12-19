// Start with ykeeody = (Y K) (B X) (D Y) and look for the rotated word dyky.
// X=O normally, or X is the independently encoded inner O. Test each single null sign.
#include <algorithm>
#include <array>
#include <cassert>
#include <iostream>
#include <fstream>
#include <string>
#include <functional>
#include <unordered_set>
#include <map>
#include <set>
#include <vector>
using namespace std;
using A=array<string,8>;
using ll=long long;
vector<string> forwardWords,reversedWords;
unordered_set<string> dict;
string rev(string s){reverse(s.begin(),s.end());return s;}
bool has(const string& s){return dict.count(s)!=0;}
struct Stats{ll n=0;A k;void add(const A& t){if(++n==1||t<k)k=t;}};
struct Test{
    string mode;
    int q0,o0,k0,e0,b0,d0,y0,x0;
    bool separate;
    array<array<Stats,4>,4> hits;
    ofstream* all=nullptr;
    void tally(const A& v){
        const auto& [q,o,k,e,b,d,y,x]=v;
        assert((!q.empty())==q0 && (!o.empty())==o0 && (!k.empty())==k0 && (!e.empty())==e0);
        assert((!b.empty())==b0 && (!d.empty())==d0 && (!y.empty())==y0 && (!x.empty())==x0);
        string r=d+y,a=q+o+k;
        array<string,8> w={a+b+x+r,a+e+x+r,a+b+y,a+b+r,o+k+e+r,y+k+b+x+r,d+y+k+y,k+e+x+r};
        for(int i=0;i<7;i++)assert(has(w[i]));
        array<bool,4> good{true,has(w[7]),has(k+e+r),false};
        good[3]=good[1]&&good[2]&&has(o+k+e+x+r)&&has(a+y)&&has(o+k+y)&&has(a+e+r)&&has(a+e+y)&&has(k+x+r)&&has(r);
        bool uniq=true;
        for(int j=0;j<7+separate;j++)for(int i=0;i<j;i++)if(v[i]==v[j])uniq=false;
        if(good[3]){*all<<mode;for(auto& x:v)*all<<" "<<(x.empty()?"-":x); *all<<"\n";}
        for(int i=0;i<4;i++){
            if(!good[i])continue;
            hits[i][0].add(v);
            if(e!=b)hits[i][1].add(v);
            if(uniq)hits[i][2].add(v);
            if(set<string>(w.begin(),w.end()).size()==8)hits[i][3].add(v);
        }
    }
    void complete(const string& qo,const string&o,const string&k,const string&b,const string&d,const string&y,const string&x){
        const string left=qo+k,right=x+d+y;
        auto it=lower_bound(forwardWords.begin(),forwardWords.end(),left);
        for(;it!=forwardWords.end() && it->compare(0,left.size(),left)==0;it++){
            auto n=int(it->size())-int(left.size())-int(right.size());
            if(n<e0||(!e0&&n))continue;
            if(it->compare(left.size()+n,right.size(),right))continue;
            string e=it->substr(left.size(),n);
            if(!has(o+k+e+d+y))continue;
            tally({qo.substr(0,qo.size()-o.size()),o,k,e,b,d,y,x});
        }
    }
    void prefixes(const string& k,const string& b,const string& d,const string& y,const string& x){
        const string suffix=k+b+x+d+y, part=separate?"":x;
        string r=rev(part+suffix);
        auto it=lower_bound(reversedWords.begin(),reversedWords.end(),r);
        for(;it!=reversedWords.end()&&it->compare(0,r.size(),r)==0;it++){
            int n=(int)it->size()-(int)suffix.size();
            if(n<q0+(separate?o0:(int)x.size()))continue;
            if(!separate&&!q0&&n!=(int)x.size())continue;
            string qo=rev(it->substr(suffix.size()));
            if(!has(qo+k+b+y)||!has(qo+k+b+d+y))continue;
            if(!separate)complete(qo,x,k,b,d,y,x);
            else for(int i=1;i<n;i++)complete(qo,qo.substr(i),k,b,d,y,x);
        }
    }
    void run(const string&m,ofstream& out,ofstream& full){
        all=&full;
        mode=m;
        q0=(m!="q");o0=(m!="o");k0=(m!="k");e0=(m!="e");b0=(m!="ee");d0=(m!="d");y0=(m!="y");
        separate=(m=="X"||m=="skipX");
        x0=separate?(m=="X"):o0;
        for(const auto& w:forwardWords){
            int n=(int)w.size();
            for(int i=y0+k0;i+b0+x0+d0+y0<=n;i++){
                for(int j=i+b0+x0;j+d0+y0<=n;j++){
                    for(int t=y0;t+k0<=i&&t+d0<=n-j;t++){
                        if(!y0&&t)break;
                        if(!k0&&t!=i)continue;
                        if(!d0&&t!=n-j)continue;
                        if(w.compare(0,t,w,n-t,t))continue;
                        string y=w.substr(0,t),k=w.substr(t,i-t),d=w.substr(j,n-j-t);
                        if(!has(d+y+k+y))continue;
                        for(int h=i+b0;h+x0<=j;h++){
                            if((!b0&&h!=i)||(!x0&&h!=j))continue;
                            prefixes(k,w.substr(i,h-i),d,y,w.substr(h,j-h));
                        }
                    }
                }
            }
        }
        cout<<mode;
        for(int i=0;i<4;i++){
            for(int t=0;t<4;t++){
                auto& s=hits[i][t];out<<mode<<" "<<i<<" "<<t<<" "<<s.n;
                cout<<" "<<s.n;
                for(auto& x:s.k)out<<" "<<(x.empty()?"-":x);
                out<<"\n";
            }
        }
        cout<<endl;
    }
};
int main(int argc,char**argv){
    ios::sync_with_stdio(false);cin.tie(nullptr);assert(argc==3);
    string w;while(cin>>w)dict.insert(w);
    for(const auto& v:dict){forwardWords.push_back(v);reversedWords.push_back(rev(v));}
    sort(forwardWords.begin(),forwardWords.end());
    sort(reversedWords.begin(),reversedWords.end());
    ofstream out(argv[1]),full(argv[2]);
    for(string m:{"none","q","o","k","e","ee","d","y","X","skipX"})Test().run(m,out,full);
}
