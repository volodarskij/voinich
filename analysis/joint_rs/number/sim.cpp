#include <algorithm>
#include <array>
#include <vector>
#include <string>
#include <iostream>
#include <random>
using namespace std;
int main(){
 int n,k;
 cin>>n>>k;
 vector<pair<int,int>> links(k);
 for(auto &p:links)cin>>p.first>>p.second;
 mt19937 gen(112477);
 vector<long long> both(n);
 for(int chapter:{428,442}){
  int count;cin>>count;
  vector<string> nums(count);
  string s;
  for(auto& x:nums){cin>>x;s+=x;}
  int L=s.size();
  for(int mode=0;mode<2;mode++){
   int match=0,at8=0,next3=0,next12=0;
   long long windows=0;
   string buf=s;
   for(int i=0;i<n;i++){
    if(mode==0){
     shuffle(nums.begin(),nums.end(),gen);
     buf.clear();for(auto &x:nums)buf+=x;
    }else shuffle(buf.begin(),buf.end(),gen);
    bool any=false,ok3=false,ok12=false;
    for(int rev=0;rev<2;rev++){
     if(rev)reverse(buf.begin(),buf.end());
     for(int j=0;j<=L-60;j++){
      const char *t=buf.data()+j;
      bool pass=true;
      for(auto [a,b]:links)if(t[a]!=t[b]){pass=false;break;}
      if(!pass)continue;
      ++windows;any=true;
      if(j==7&&!rev)at8++;
      if(j+63<=L&&t[62]==t[5]){
        ok3=true;
        if(j+72<=L&&t[63]==t[7]&&t[69]==t[61]&&t[71]==t[20])ok12=true;
      }
     }
    }
    match+=any;next3+=ok3;next12+=ok12;
    if(!mode)both[i]|=any;
   }
   cout<<chapter<<"\t"<<(mode?"letters":"numerals")<<"\t"<<n<<"\t"<<match<<"\t"<<windows<<"\t"<<at8<<"\t"<<next3<<"\t"<<next12<<"\n";
  }
 }
 int m=0;for(auto z:both)m+=z;
 cout<<"both\tnumerals\t"<<n<<"\t"<<m<<"\t-\t-\t-\t-\n";
}
