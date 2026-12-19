#include <algorithm>
#include <vector>
extern "C" void score(int n,int m,int reps,const int *s,const int *perm,int *out){
 std::vector<int> a(m+1),b(m+1);
 for(int k=0;k<reps;k++){
  std::fill(a.begin(),a.end(),0);std::fill(b.begin(),b.end(),0);int high=0;
  for(int i=0;i<n;i++){
   int u=0,v=0;
   for(int j=1;j<=m;j++){
    int t=s[i*m+perm[k*m+j-1]],x=a[j],y=b[j];
    a[j]=std::max({a[j-1],x,u+t});
    b[j]=std::max({0,b[j-1]-1,y-1,v+(t?t:-2)});
    high=std::max(high,b[j]);u=x;v=y;
   }
  }
  out[k*2]=a[m];out[k*2+1]=high;
 }
}
