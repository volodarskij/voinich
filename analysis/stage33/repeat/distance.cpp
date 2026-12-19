#include <algorithm>
#include <cstdlib>
#include <iostream>
#include <string>
#include <vector>
using namespace std;
struct Item {string page,line,a,b;};
bool readItem(Item& row) { return bool(cin >> row.page >> row.line >> row.a >> row.b); }
// Первое слово — часть запроса, фиксированные запросы и контроль до 7 букв.
int edit(const string& a, const string& b){
    if (a.size()>7) abort();
    int d[8];
    for(int i=0;i<=(int)a.size();i++) d[i]=i;
    for(char c:b){
        int prev=d[0]++;
        for(int i=1;i<=(int)a.size();i++){
            int t=d[i];
            d[i]=min({d[i]+1,d[i-1]+1,prev+(a[i-1]!=c)});
            prev=t;
        }
    }
    return d[a.size()];
}
int main(){
    size_t n;cin>>n;
    vector<Item> corpus(n);
    for(auto& row:corpus) if(!readItem(row)) abort();
    Item q;
    while(readItem(q)){
        int best=999, out=999, same=999;
        vector<size_t> nearest;
        for(size_t i=0;i<n;i++){
            const auto& row=corpus[i];
            int d=edit(q.a,row.a)+edit(q.b,row.b);
            if(d<best){best=d;nearest.clear();}
            if(d==best) nearest.push_back(i);
            if(row.page!=q.page) out=min(out,d);
            if(row.line==q.line) same=min(same,d);
        }
        cout<<best<<" "<<out<<" "<<same;
        for(size_t x:nearest) cout<<" "<<x;
        cout<<"\n";
    }
}
