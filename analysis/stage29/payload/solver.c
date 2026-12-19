// Coordinate descent in the dual of L2-regularized logistic loss.
// Rows x encode features of original minus foil. Every target is +1.
#include <math.h>
#include <stdlib.h>
#include <stdint.h>
void predict(int n, int dim, int *ptr, int *index, float *value, int *group, int folds, int epochs, double *out) {
  double *w=calloc(dim,sizeof(double)), *alpha=calloc(n,sizeof(double)), *norm=calloc(n,sizeof(double));
  int *order=malloc(n*sizeof(int));
  for (int i=0;i<n;i++) {
    order[i]=i;
    for(int k=ptr[i];k<ptr[i+1];k++) norm[i]+=value[k]*value[k];
  }
  for(int fold=0;fold<folds;fold++){
    for(int j=0;j<dim;j++) w[j]=0.;
    for(int i=0;i<n;i++) alpha[i]=0.;
    uint32_t seed=130066+fold;
    for(int e=0;e<epochs;e++) {
      for(int t=n-1;t>0;t--) {
        seed=1664525u*seed+1013904223u;
        int r=seed%(t+1); int z=order[t]; order[t]=order[r]; order[r]=z;
      }
      for(int t=0;t<n;t++){
        int i=order[t]; if(group[i]==fold)continue;
        int a=ptr[i],b=ptr[i+1]; double score=0.;
        for(int k=a;k<b;k++)score+=w[index[k]]*value[k];
        double old=alpha[i],x=old>0?old:0.5;
        for(int step=0;step<25;step++){
          double g=score+norm[i]*(x-old)+log(x/(1.-x));
          if(fabs(g)<1e-9)break;
          double next=x-g/(norm[i]+1./(x*(1.-x)));
          if(next<=0)next=.2*x;
          if(next>=1.)next=.8+.2*x;
          x=next;
        }
        for(int k=a;k<b;k++)w[index[k]]+=(x-old)*value[k];
        alpha[i]=x;
      }
    }
    for(int i=0;i<n;i++)if(group[i]==fold){
      double score=0.;
      for(int k=ptr[i];k<ptr[i+1];k++)score+=w[index[k]]*value[k];
      out[i]=score;
    }
  }
  free(w); free(alpha); free(norm); free(order);
}
