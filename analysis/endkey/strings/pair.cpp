// Use only the two inserted words as anchors. No other word is needed for generation.
// A word H+U+F with H=Q+O+K, F=O+D+Y determines all values except U's counterpart.
// Keep prefix/suffix groups only when F starts with a non-boundary character of H.
#include <algorithm>
#include <array>
#include <cassert>
#include <iostream>
#include <fstream>
#include <map>
#include <unordered_set>
#include <unordered_map>
#include <string>
#include <vector>
#include <cstdint>
using namespace std;
using A=array<string,7>;
using ll=long long;
int main(int argc,char**argv){
    ios::sync_with_stdio(false);cin.tie(nullptr);assert(argc==3);
    ifstream words(argv[1]);
    vector<string> names,utf;
    for(string w;words>>w;){
        names.push_back(w);
        string x="";
        for(size_t i=0;i<w.size();i++){
            if(w[i]=='e'&&i+1<w.size()&&w[i+1]=='e'){x+='B';i++;}
            else x+=w[i];
        }
        assert(x.find_first_not_of("qokeBdy")==string::npos);
        utf.push_back(x);
    }
    assert(names.size()<=64);
    unordered_set<string> dict;
    for(string w;cin>>w;)dict.insert(w);
    unordered_map<string,vector<string>> groups;
    for(const string&w:dict)for(int i=3;i<=(int)w.size()-4;i++)
        for(int j=i+1;j<=(int)w.size()-3;j++){
            size_t p=w.find(w[j],1);
            if(p>=(size_t)i-1)continue;
            groups[w.substr(0,i)+" "+w.substr(j)].push_back(w.substr(i,j-i));
        }
    cout<<"valid H,F pairs "<<groups.size()<<endl;
    using Mask=uint64_t;
    struct Result {ll n=0;A first;};
    array<map<Mask,Result>,2> counts;
    ll n[2]={},unique[2]={};
    array<int,128> ind{};
    for(int i=0;i<7;i++)ind[(int)"qokeBdy"[i]]=i;
    for(auto&entry:groups){
        auto pos=entry.first.find(' ');
        string p=entry.first.substr(0,pos),f=entry.first.substr(pos+1);
        auto& us=entry.second;
        sort(us.begin(),us.end());
        for(size_t i=1;i+1<p.size();i++){
            for(size_t j=1;i+j<p.size()&&j+1<f.size();j++){
                if(p[i+j-1]!=f[j-1])break;
                string q=p.substr(0,i),o=f.substr(0,j),k=p.substr(i+j);
                for(size_t z=j+1;z<f.size();z++){
                    A key={q,o,k,"","",f.substr(j,z-j),f.substr(z)};
                    for(const auto& e:us)for(const auto& b:us){
                        key[3]=e;key[4]=b;
                        int mode=(e==b);
                        ++n[mode];
                        bool inj=true;
                        for(int l=1;l<7;l++)for(int r=0;r<l;r++)if(key[l]==key[r])inj=false;
                        unique[mode]+=inj;
                        Mask mask=0;
                        for(size_t a=0;a<utf.size();a++){
                            string dec;
                            for(char ch:utf[a])dec+=key[ind[(int)ch]];
                            if(dict.count(dec))mask|=Mask(1)<<a;
                        }
                        auto& row=counts[mode][mask];++row.n;
                        if(row.n==1||key<row.first)row.first=key;
                    }
                }
            }
        }
    }
    ofstream out(argv[2]);
    for(int m=0;m<2;m++){
        cout<<"merged "<<m<<" oriented solutions "<<n[m]<<" injective "<<unique[m]<<" coverage patterns "<<counts[m].size()<<endl;
        for(auto& [a,r]:counts[m]){
            out<<m<<" "<<a<<" "<<r.n;
            for(auto& s:r.first)out<<" "<<s;
            out<<"\n";
        }
    }
}
