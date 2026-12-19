#include <algorithm>
#include <string>
#include <vector>
#include <iostream>
#include <numeric>
using namespace std;
int main(){
 vector<string> page;string id,word,last;
 while(cin>>id>>word){
  if(id!=last){page.clear();last=id;}
  vector<int> d(word.size()+1);
  int best=999,parent=-1;
  vector<int> near;
  for(int i=page.size()-1;i>=0;--i){
   const auto& a=page[i];
   if(abs(int(a.size())-int(word.size()))>max(1,best-1))continue;
   iota(d.begin(),d.end(),0);
   for(auto x:a){
    int prev=d[0]++;
    for(int j=1;j<int(d.size());j++){
     int tmp=d[j];d[j]=min({d[j]+1,d[j-1]+1,prev+(x!=word[j-1])});prev=tmp;
    }
   }
   if(d.back()<best){best=d.back();parent=i;}
   if(d.back()<=1)near.push_back(i);
  }
  cout<<parent<<" "<<best;
  for(auto i:near)cout<<" "<<i;
  cout<<"\n";page.push_back(word);
 }
}
