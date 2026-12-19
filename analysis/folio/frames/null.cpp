#include <bits/stdc++.h>
using namespace std;
struct Obs{int l,r,x,q;};
int main(){
 vector<Obs> a; Obs o;
 while(cin>>o.l>>o.r>>o.x>>o.q)a.push_back(o);
 sort(a.begin(),a.end(),[](auto u,auto v){return tie(u.x,u.q)<tie(v.x,v.q);});
 int n=a.size();vector<int> r,ids(n);vector<pair<int,int>> bins;
 for(int i=0;i<n;++i){r.push_back(a[i].r);ids[i]=i;
 if(!i||a[i].x!=a[i-1].x||a[i].q!=a[i-1].q)bins.push_back({i,i+1});else bins.back().second++;}
 mt19937 gen(408);
 for(int b=0;b<2000;++b){
 if(b)for(auto [l,h]:bins)shuffle(r.begin()+l,r.begin()+h,gen);
 vector<long long> key(n);
 for(int i=0;i<n;i++)key[i]=a[i].l*100000LL+r[i];
 sort(ids.begin(),ids.end(),[&](int i,int j){return key[i]<key[j];});
 vector<pair<long long,long long>> v;int frames=0;
 for(int i=0,h;i<n;i=h){
 h=i+1;while(h<n&&key[ids[h]]==key[ids[i]])h++;
 bool ok=false;
 for(int j=i;j<h;j++)for(int k=j+1;k<h;k++){
 auto x=a[ids[j]],y=a[ids[k]];if(x.x==y.x||x.q==y.q)continue;
 v.emplace_back(min(x.x,y.x)*100000LL+max(x.x,y.x),key[ids[i]]);ok=true;
 }
 frames+=ok;
 }
 sort(v.begin(),v.end());v.erase(unique(v.begin(),v.end()),v.end());
 int rep=0,both=0;
 for(int i=0,h;i<int(v.size());i=h){
 h=i+1;while(h<int(v.size())&&v[i].first==v[h].first)h++;
 if(h==i+1)continue;
 rep++;bool diff=false;
 for(int j=i;j<h;j++)for(int k=j+1;k<h;k++)
 if(v[j].second/100000!=v[k].second/100000&&v[j].second%100000!=v[k].second%100000)diff=true;
 both+=diff;
 }
 cout<<frames<<" "<<rep<<" "<<both<<"\n";
 }
}
