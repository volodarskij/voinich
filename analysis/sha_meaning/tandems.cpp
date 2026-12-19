// Every interval [i,i+p) contains exactly one multiple of p.
// At this point compare the two copies forwards and backwards.
#include <iostream>
#include <string>
#include <algorithm>
using namespace std;
int main(){
    ios::sync_with_stdio(false);cin.tie(nullptr);
    string s;
    int id=0;
    while(cin>>s){
        int n=s.size();
        for(int p=1;p<=n/2;p++){
            for(int j=0;j+p<n;j+=p){
                if(s[j]!=s[j+p])continue;
                int left=0,right=1;
                while(right<p&&j+p+right<n&&s[j+right]==s[j+p+right])++right;
                while(left<p-1&&j>left&&s[j-left-1]==s[j+p-left-1])++left;
                for(int i=j-left;i<=j+right-p;++i){
                    int count=2;
                    while(i+(count+1)*p<=n&&s.compare(i,p,s,i+count*p,p)==0)++count;
                    cout<<id<<' '<<i<<' '<<p<<' '<<count<<'\n';
                }
            }
        }
        ++id;
    }
}
