// Read already enumerated tables from fit.cpp one at a time. Never sees ground truth.
#include <fstream>
#include <string>
#include <cassert>
#include <iostream>
#include <array>
#include <algorithm>
using namespace std;
using Key=array<string,128>;
bool found(const string& s, const string& target, const Key& table){
    for(size_t i=0;i<s.size();i++){
        size_t k=0;
        for(size_t j=i;j<s.size();j++){
            auto &v=table[int(s[j])];
            if(v.empty()||target.compare(k,v.size(),v)!=0)break;
            k+=v.size();
            if(k==target.size())return true;
        }
    }
    return false;
}
struct Summary{
    int n=0;
    Key fixed;
    void add(const Key& x){
        if(!n++)fixed=x;
        else for(int i=65;i<123;i++)if(!fixed[i].empty()&&fixed[i]!=x[i])fixed[i]="";
    }
    void emit(){cout<<n<<'\t';for(int i=65;i<123;i++)if(!fixed[i].empty())cout<<char(i)<<"="<<fixed[i]<<" ";}
};
int main(int argc,char**argv){
    ios::sync_with_stdio(false);cin.tie(nullptr);
    assert(argc==2);
    ifstream f(argv[1]);string id,april,may,u,v;
    string s;
    while(cin>>id>>april>>u>>may>>v){
        for(int i=0;i<9;i++){
            assert(getline(f,s,'\t'));
            if(!i)assert(s==id);
        }
        Summary a,b;Key current;
        string token;token.reserve(2);
        while(true){
            auto c=f.get();
            if(c=='\n')break;
            if(c=='|')continue;
            assert(c>=65&&c<=122&&f.get()=='=');
            token=char(f.get());c=static_cast<int>(c);
            auto d=f.get();
            if(d!=' '){token+=char(d);assert(f.get()==' ');}
            current[c]=token;
            if(f.peek()=='|'||f.peek()=='\n'){
                a.add(current);
                if(found(u,april,current)&&found(v,may,current))b.add(current);
                for(auto& t:current)t.clear();
            }
        }
        cout<<id<<'\t';a.emit();cout<<'\t';b.emit();cout<<'\n';
    }
    assert(f.peek()==EOF);
    return 0;
}
