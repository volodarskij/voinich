// Transfer a frozen partial substitution into full independent rows.
// Unknown types are wildcards. Repeated unknowns must still agree.
#include <algorithm>
#include <cassert>
#include <fstream>
#include <iostream>
#include <utility>
#include <vector>
using namespace std;
int main(int argc,char **argv){
    assert(argc==2||argc==3);
    ios::sync_with_stdio(false);cin.tie(nullptr);
    ifstream f(argv[1],ios::binary|ios::ate);
    int n=f.tellg()/4;
    vector<int>s(n);f.seekg(0);f.read((char*)s.data(),4*n);
    vector<int>span(n+1);for(int i=n-1;i>=0;i--)span[i]=s[i]?span[i+1]+1:0;
    vector<vector<int>>ix(*max_element(s.begin(),s.end())+1);
    for(int j=0;j<n;j++)if(s[j])ix[s[j]].push_back(j);
    int size;
    while(cin>>size){
        int x[3],l[3];for(int i=0;i<3;i++)cin>>x[i]>>l[i];
        vector<int>w(size);
        vector<pair<int,int>>known,eq;
        for(int i=0;i<size;i++){
            cin>>w[i];
            if(w[i]>0)known.emplace_back(ix[w[i]].size(),i);
            else for(int j=0;j<i;j++)if(w[i]==w[j]){eq.emplace_back(j,i);break;}
        }
        assert(!known.empty());
        sort(known.begin(),known.end());
        int a=known[0].second;
        int count=0,pos=-1;
        for(int j:ix[w[a]]){
            int p=j-a;
            if(p<0||span[p]<size)continue;
            bool ok=true;
            for(int h=1;h<int(known.size());h++){
                int b=known[h].second;if(s[p+b]!=w[b]){ok=false;break;}
            }
            if(!ok)continue;
            for(auto [b,c]:eq)if(s[p+b]!=s[p+c]){ok=false;break;}
            for(int h=0;h<3;h++)if(p<x[h]+l[h]&&x[h]<p+size)ok=false;
            if(ok){if(!count)pos=p;count++;if(argc==3)cout<<p<<' ';}
        }
        if(argc==3)cout<<"\n";else cout<<count<<" "<<pos<<"\n";
    }
}
