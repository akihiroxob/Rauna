#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <array>
#include <limits>
using namespace std;
struct V {
 double x=0,y=0,z=0;
 V operator+(V b) const {return {x+b.x,y+b.y,z+b.z};}
 V operator-(V b) const {return {x-b.x,y-b.y,z-b.z};}
 V operator*(double a) const {return {x*a,y*a,z*a};}
 V& operator+=(V b){x+=b.x;y+=b.y;z+=b.z;return *this;}
};
inline double dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
inline V cross(V a,V b){return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
inline double norm(V a){return sqrt(dot(a,a));}
double mu[4]={132712440041.2794,398600.435507,4902.800118*0.035,4902.800118*0.75};
constexpr double AU=149597870.7, yr=365.25*86400., PI=3.141592653589793;
constexpr double J2=0.00108263,R=6371.,Cfac=.3307,omega=2*PI/86164.0905;
struct State {V r[4],v[4],a[4]; V spin{sin(23.4*PI/180),0,cos(23.4*PI/180)},ds;};
V unit(V p){return p*(1./norm(p));}
void oblateness(State &s){
 s.ds={};
 for(int j: {0,2,3}){
  V r=s.r[j]-s.r[1];double d=norm(r);V u=r*(1./d);
  double c=dot(s.spin,u),d3=d*d*d;
  V aj=(u*(5*c*c-1)-s.spin*(2*c))*(1.5*J2*mu[1]*R*R/(d3*d));
  s.a[j]+=aj;s.a[1]+=aj*(-mu[j]/mu[1]);
  s.ds+=cross(u,s.spin)*(3*mu[j]/d3*J2/(Cfac*omega)*c);
 }
}
double tilt(State &s){
 V r=s.r[1]-s.r[0], v=s.v[1]-s.v[0];
 for(int j=2;j<4;j++){r+=(s.r[j]-s.r[1])*(mu[j]/(mu[1]+mu[2]+mu[3]));v+=(s.v[j]-s.v[1])*(mu[j]/(mu[1]+mu[2]+mu[3]));}
 return acos(clamp(dot(s.spin,unit(cross(r,v))),-1.,1.))*180./PI;
}
double tide(State &s){
 double re=0,im=0;
 for(int j: {0,2,3}){
 V r=s.r[j]-s.r[1];double d=norm(r),w=mu[j]/(d*d*d);
 re+=w*(r.x*r.x-r.y*r.y)/(d*d);im+=w*2*r.x*r.y/(d*d);
 }return hypot(re,im)/(4902.800118/pow(384400.,3));
}

void acc(State &s, double &di, double &do_, double &dm){
 for(int i=0;i<4;i++) s.a[i]={};
 for(int i=0;i<4;i++)for(int j=i+1;j<4;j++){
   V d=s.r[j]-s.r[i]; double p=dot(d,d),r=sqrt(p); V f=d*(1./(p*r));
   s.a[i]+=f*mu[j];s.a[j]+=f*(-mu[i]);
   if(i==1&&j==2)di=r; if(i==1&&j==3)do_=r; if(i==2&&j==3)dm=r;
 }
}
double energy(const State &s){
 double E=0;for(int i=0;i<4;i++){E+=0.5*mu[i]*dot(s.v[i],s.v[i]);for(int j=i+1;j<4;j++)E-=mu[i]*mu[j]/norm(s.r[j]-s.r[i]);}return E;
}
void elements(V r,V v,double GM,double& a,double& e){
 double d=norm(r); a=1./(2./d-dot(v,v)/GM);
 V ev=cross(v,cross(r,v))*(1./GM)-r*(1./d);e=norm(ev);
}
struct Range{double lo=1e100,hi=-1e100;void add(double x){lo=min(lo,x);hi=max(hi,x);}};
struct Stats{Range r[3],a[2],e[2],inc;double maxerr=0.;};
void sample(Stats &s, const State &st,double E0){
 for(int j=0;j<2;j++){
   int i=j+2;double a,e;elements(st.r[i]-st.r[1], st.v[i]-st.v[1],mu[1]+mu[i],a,e);s.a[j].add(a);s.e[j].add(e);
 }
 V h1=cross(st.r[2]-st.r[1],st.v[2]-st.v[1]),h2=cross(st.r[3]-st.r[1],st.v[3]-st.v[1]);
 s.inc.add(acos(clamp(dot(h1,h2)/(norm(h1)*norm(h2)),-1.,1.))*180./PI);
 s.maxerr=max(s.maxerr,abs((energy(st)-E0)/E0));
}
void show(Stats& s, double y){
 printf("year=%.0f inner_dist=%.2f..%.2f outer_dist=%.2f..%.2f min_moon_sep=%.2f inner_a=%.2f..%.2f outer_a=%.2f..%.2f inner_e=%.6f..%.6f outer_e=%.6f..%.6f mutual_i=%.6f..%.6f max_energy_rel_error=%.3g\n",y,s.r[0].lo,s.r[0].hi,s.r[1].lo,s.r[1].hi,s.r[2].lo,s.a[0].lo,s.a[0].hi,s.a[1].lo,s.a[1].hi,s.e[0].lo,s.e[0].hi,s.e[1].lo,s.e[1].hi,s.inc.lo,s.inc.hi,s.maxerr);
}
int main(int argc,char**argv){
 double years=atof(argv[1]),dt=atof(argv[2])*3600,phase=atof(argv[3])*PI/180.,inc=atof(argv[4])*PI/180.,ei=atof(argv[5]),eo=atof(argv[6]);
 bool earth=argc>7&&atoi(argv[7]); if(earth){mu[2]=0;mu[3]=4902.800118;} double aouter=earth?384400:400000; State s; double m12=mu[1]+mu[2],m123=m12+mu[3],mt=mu[0]+m123;
 // Jacobi relative coordinates, initially at periapses; inclination is relative to ecliptic.
 V ri{200000*(1-ei)*cos(phase),200000*(1-ei)*sin(phase)*cos(inc),200000*(1-ei)*sin(phase)*sin(inc)};
 double vi=sqrt(m12/200000*(1+ei)/(1-ei));
 V ui{-vi*sin(phase),vi*cos(phase)*cos(inc),vi*cos(phase)*sin(inc)};
 V ro{aouter*(1-eo),0,0},uo{0,sqrt(m123/aouter*(1+eo)/(1-eo)),0};
 V rp{AU,0,0},up{0,sqrt(mt/AU),0};
 s.r[0]=rp*(-m123/mt);s.v[0]=up*(-m123/mt);
 V B=rp*(mu[0]/mt), U=up*(mu[0]/mt),B12=B-ro*(mu[3]/m123),U12=U-uo*(mu[3]/m123);
 s.r[1]=B12-ri*(mu[2]/m12);s.v[1]=U12-ui*(mu[2]/m12);
 s.r[2]=B12+ri*(mu[1]/m12);s.v[2]=U12+ui*(mu[1]/m12);
 s.r[3]=B+ro*(m12/m123);s.v[3]=U+uo*(m12/m123);
 double di,do_,dm;acc(s,di,do_,dm);oblateness(s);double E0=energy(s);Stats total,bin;
 long long n=llround(years*yr/dt), samples=max(1LL,llround(86400/dt)),report=max(1LL,llround(1000*yr/dt));
 double prev[2]={atan2(ri.y,ri.x),atan2(ro.y,ro.x)},turns[2]={0,0};
 Range obliq,tides;double az=atan2(s.spin.y,s.spin.x),spin_turns=0;for(long long k=0;k<=n;k++){
  total.r[0].add(di);total.r[1].add(do_);total.r[2].add(dm);
  bin.r[0].add(di);bin.r[1].add(do_);bin.r[2].add(dm);
  if(k%samples==0||k==n){
   sample(total,s,E0);sample(bin,s,E0);
   obliq.add(tilt(s));tides.add(tide(s));double thspin=atan2(s.spin.y,s.spin.x);spin_turns+=remainder(thspin-az,2*PI);az=thspin;
   for(int j=0;j<2;j++){V r=s.r[j+2]-s.r[1];double th=atan2(r.y,r.x);turns[j]+=remainder(th-prev[j],2*PI);prev[j]=th;}
  }
  if(k>0&&(k%report==0||k==n)){printf("BIN ");show(bin,k*dt/yr);bin=Stats{};fflush(stdout);}
  if(di<7000||do_<8000||dm<2150||di>1500000||do_>1500000||!isfinite(di)){puts("FAIL collision/escape/invalid");break;}
  if(k==n)break;
  s.spin=unit(s.spin+s.ds*(dt*0.5));
  for(int j=0;j<4;j++){s.v[j]+=s.a[j]*(dt*0.5);s.r[j]+=s.v[j]*dt;}
  acc(s,di,do_,dm);oblateness(s);
  s.spin=unit(s.spin+s.ds*(dt*0.5));
  for(int j=0;j<4;j++)s.v[j]+=s.a[j]*(dt*0.5);
 }
 printf("SPIN obliquity=%.8f..%.8f precession_period_years=%.4f tide_metric=%.5f..%.5f\n",obliq.lo,obliq.hi,abs(years*2*PI/spin_turns),tides.lo,tides.hi);printf("TOTAL ");show(total,years);printf("mean_period_days inner=%.8f outer=%.8f\n",years*365.25*2*PI/turns[0],years*365.25*2*PI/turns[1]);
}
