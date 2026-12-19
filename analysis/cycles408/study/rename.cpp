// All 10! movements of the paired lists relative to the 10 sign types.
// Data include two independently indexed slots in each renamed label.
#include <iostream>
#include <algorithm>
#include <array>
#include <vector>
#include <string>
#include <cassert>
using namespace std;
struct Item {int fold,target,font,readingL,readingR,spot;};
int main(){
    char ab[2][2][160]={};
    for(int t=0;t<2;t++)for(int j=0;j<2;j++){
        string q;cin>>q;
        assert(q.size()==10);
        for(int i=0;i<10;i++)ab[t][j][i]=q[i];
        for(int i=97;i<123;i++)ab[t][j][i]=i;
    }
    vector<Item> rows;Item u;
    while(cin>>u.fold>>u.target>>u.font>>u.readingL>>u.readingR>>u.spot)rows.push_back(u);
    // Groups 0-3 are signs, 4-7 months. Extra rows report the joint best.
    for(int strict=1;strict>=0;--strict){
        long long hist[11][3]={},spot=0,n=0;int order[160];
        for(int i=0;i<160;i++)order[i]=i;
        vector<Item> active;
        for(auto z:rows)if(!strict||(z.readingL<10 && z.readingR<10))active.push_back(z);
        do{
            int points[8]={};
            for(auto& a:active){
                auto &t=ab[a.font];int k=order[a.target];
                if(t[0][order[a.readingL]]==t[0][k] && t[1][order[a.readingR]]==t[1][k]){
                    points[a.font*4+a.fold]|=1<<(a.target-1);
                    if(a.spot && a.font==0)spot++;
                }
            }
            int peak[2]={};
            for(int j=0;j<8;j++){
                int hits=__builtin_popcount(points[j]);hist[j][hits]++;
                peak[j/4]=max(peak[j/4],hits);
            }
            hist[8][peak[0]]++;hist[9][peak[1]]++;
            hist[10][max(peak[0],peak[1])]++;
            if(n==0){assert(points[2]==2);for(int j=0;j<8;j++)if(j!=2)assert(!points[j]);}
            n++;
        }while(next_permutation(order,order+10));
        assert(n==3628800);
        for(int j=0;j<=10;j++){
            cout<<strict<<" "<<j<<" "<<hist[j][0]<<" "<<hist[j][1]<<" "<<hist[j][2]<<" "<<spot<<"\n";
        }
    }
}
