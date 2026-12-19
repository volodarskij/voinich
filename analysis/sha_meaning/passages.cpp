// Exact window joining via a bit set per separation of two repeated positions.
#include <cstdint>
#include <iostream>
#include <vector>
#include <utility>
#include <algorithm>
#include <string>
using namespace std;
using bits=uint64_t;
struct Link {int i,d;};

int main(){
    ios::sync_with_stdio(false); cin.tie(nullptr);
    string x;
    int width,q;
    if(!(cin>>width>>q>>x)) return 1;
    const int n=x.size();
    if(n<width||width<1)return 2;
    vector<vector<bits>> eq(width,vector<bits>((n+63)/64+2));
    vector<int> freq(width);
    for(int d=1;d<width;d++){
        for(int i=0;i+d<n;i++){
            if(x[i]==x[i+d]) {
                eq[d][i/64]|=bits(1)<<(i&63);
                ++freq[d];
            }
        }
    }
    vector<bits> ok((n-width+64)/64,0);
    int last=-1;
    for(int i=0;i<n;i++){
        if(x[i]=='#')last=i;
        if(i-last>=width){
            int pos=i-width+1;
            ok[pos/64]|=bits(1)<<(pos&63);
        }
    }
    for(int z=0;z<q;z++){
        int id,links;
        cin>>id>>links;
        vector<Link> rows(links);
        for(auto& row:rows){
            cin>>row.i>>row.d;
            if(row.i<0||row.d<1||row.i+row.d>=width)return 3;
        }
        stable_sort(rows.begin(),rows.end(),[&](Link a,Link b){return freq[a.d]<freq[b.d];});
        for(int k=0;k<int(ok.size());k++){
            bits valid=ok[k];
            for(auto& row:rows){
                if(!valid)break;
                int u=k+row.i/64,t=row.i&63;
                const auto& a=eq[row.d];
                bits match=a[u]>>t;
                if(t)match|=(a[u+1]<<(64-t));
                valid&=match;
            }
            while(valid){
                int pos=64*k+__builtin_ctzll(valid);
                cout<<id<<' '<<pos<<'\n';
                valid &= valid-1;
            }
        }
    }
    return cin.fail()?4:0;
}
