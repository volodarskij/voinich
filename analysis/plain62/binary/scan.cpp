#include <bits/stdc++.h>
using namespace std;
using U=uint64_t;
constexpr int N=100;
int main(){
    ios::sync_with_stdio(false);cin.tie(nullptr);
    int m;cin>>m;
    const int blocks=(m+63)/64;
    vector<vector<U>> cols(N,vector<U>(blocks));
    for(int i=0;i<m;i++){
        string t;cin>>t;
        assert(t.size()==N);
        for(int j=0;j<N;j++) if(t[j]=='1') cols[j][i/64]|=1ULL<<(i%64);
    }
    vector<U> ones(blocks,~U(0)), cur(blocks);
    if(m%64) ones.back()=(1ULL<<(m%64))-1;
    int rep,n;
    while(cin>>rep>>n){
        long long pairs=0,fit=0,full=0,held=0;
        int mx=-1; string winner;
        for(int idx=0;idx<n;idx++){
            string s;cin>>s;
            for(int start=0;start<(int)s.size();start++){
                int seen[26]={}, lim=min(N,(int)s.size()-start);
                int filled=0;cur=ones;
                for(int j=0;j<lim;j++){
                    int &first=seen[s[start+j]-'a'];
                    if(first==0) first=j+1;
                    else{
                        const U *x=cols[first-1].data(),*y=cols[j].data();
                        U any=0;
                        for(int k=0;k<blocks;k++) any|=(cur[k]&=~(x[k]^y[k]));
                        if(!any)break;
                    }
                    filled++;
                    if(j==39||j==59){
                        for(int k=0;k<blocks;k++){
                            if(!cur[k])continue;
                            if(j==39)fit+=__builtin_popcountll(cur[k]);
                            else{
                                full+=__builtin_popcountll(cur[k]);
                                bool fixed=true;
                                for(int l=40;l<60;l++)if(seen[s[start+l]-'a']>40)fixed=false;
                                if(fixed)held+=__builtin_popcountll(cur[k]);
                            }
                            if(rep==0||rep<0)for(U mask=cur[k];mask;mask&=mask-1)
                                cout<<"M "<<rep<<" "<<idx<<" "<<start<<" "<<(k*64+__builtin_ctzll(mask))<<" "<<filled<<"\n";
                        }
                    }
                }
                pairs+=m;
                if(filled>mx){
                    mx=filled;
                    // Reconstruct the surviving set before the first conflict.
                    vector<U> z=ones;
                    for(int j=0;j<mx;j++){
                        int f=seen[s[start+j]-'a']-1;
                        for(int k=0;k<blocks;k++) z[k]&=~(cols[f][k]^cols[j][k]);
                    }
                    int k=0;while(!z[k])k++;
                    winner=to_string(idx)+" "+to_string(start)+" "+to_string(k*64+__builtin_ctzll(z[k]));
                }
            }
        }
        cout<<"R "<<rep<<" "<<pairs<<" "<<fit<<" "<<full<<" "<<held<<" "<<mx<<" "<<winner<<"\n"<<flush;
    }
}
