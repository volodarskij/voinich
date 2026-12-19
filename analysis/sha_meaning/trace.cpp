// Maximum-score path along a circular contour. Penalize radial variation.
#include <cstdint>
#include <cmath>
#include <algorithm>
#include <vector>
extern "C" void trace(float* z,int n,int r,int steps,float cost,int32_t* curve){
    std::vector<float> last(r,0),now(r);
    std::vector<int> back(steps*r);
    for(int t=0;t<steps;t++){
        int offset=t*r;
        for(int i=0;i<r;i++){
            now[i]=last[i];
            back[offset+i]=i;
        }
        for(int i=1;i<r;i++){
            if(now[i-1]-cost>now[i]){
                now[i]=now[i-1]-cost;
                back[offset+i]=back[offset+i-1];
            }
        }
        for(int i=r-2;i>=0;i--){
            if(now[i+1]-cost>now[i]){
                now[i]=now[i+1]-cost;
                back[offset+i]=back[offset+i+1];
            }
        }
        for(int i=0;i<r;i++)last[i]=now[i]+z[(t%n)*r+i];
    }
    int w=std::max_element(last.begin(),last.end())-last.begin();
    for(int t=steps-1;t>=0;t--){
        if(t>=n&&t<2*n)curve[t-n]=w;
        w=back[t*r+w];
    }
}
