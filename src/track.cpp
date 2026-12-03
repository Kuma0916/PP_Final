#include "racing/model.hpp"
#include <algorithm>
#include <array>
#include <cmath>
#include <fstream>
#include <sstream>
#include <stdexcept>

namespace racing {
namespace {
Track load_track_impl(const std::string& path, int samples, bool smooth, double reference_spacing=0) {
  if (samples < 16) throw std::invalid_argument("track requires at least 16 samples");
  std::ifstream file(path);
  if (!file) throw std::runtime_error("cannot open track: " + path);
  std::vector<std::array<double,4>> points;
  std::string line;
  while (std::getline(file,line)) {
    if (line.empty() || line[0]=='#') continue;
    std::replace(line.begin(),line.end(),',',' ');
    std::istringstream row(line);
    std::array<double,4> p{};
    if (!(row>>p[0]>>p[1]>>p[2]>>p[3])) throw std::runtime_error("expected x,y,width_right,width_left");
    for (double value:p) if (!std::isfinite(value)) throw std::runtime_error("nonfinite track value");
    if (p[2]<=0 || p[3]<=0) throw std::runtime_error("track widths must be positive");
    if (!points.empty() && std::hypot(p[0]-points.back()[0],p[1]-points.back()[1])<1e-8)
      throw std::runtime_error("duplicate consecutive track points");
    points.push_back(p);
  }
  if (points.size()>1 && std::hypot(points.front()[0]-points.back()[0],
                                  points.front()[1]-points.back()[1])<1e-8) points.pop_back();
  int count=static_cast<int>(points.size());
  if (count<4) throw std::runtime_error("track requires at least four distinct points");
  std::vector<double> arc(count+1,0);
  for (int i=0;i<count;++i) {
    int j=(i+1)%count;
    arc[i+1]=arc[i]+std::hypot(points[j][0]-points[i][0],points[j][1]-points[i][1]);
  }
  const auto raw_points=points;
  const auto raw_arc=arc;
  if(smooth && reference_spacing>0) {
    // The reference knot scale is a physical modeling parameter independent
    // of the fitness sample count. Coarsening removes digitization-scale
    // curvature noise; the unsmoothed CSV widths still define feasibility.
    count=std::max(4,int(std::ceil(raw_arc.back()/reference_spacing)));
    points.resize(count);arc.resize(count+1);
    for(int i=0;i<=count;++i)arc[i]=raw_arc.back()*i/count;
    for(int i=0;i<count;++i) {
      int a=std::min(int(raw_points.size())-1,int(std::upper_bound(raw_arc.begin(),raw_arc.end(),arc[i])-raw_arc.begin())-1);
      int b=(a+1)%raw_points.size();double t=(arc[i]-raw_arc[a])/(raw_arc[a+1]-raw_arc[a]);
      for(int axis=0;axis<4;++axis)points[i][axis]=(1-t)*raw_points[a][axis]+t*raw_points[b][axis];
    }
  }
  // Periodic cubic Hermite interpolation in cumulative raw chord length.
  std::vector<std::array<double,3>> slope(count),second(count);
  auto value_at=[&](int i,int axis) {return axis==2?std::max(points[i][2],points[i][3]):points[i][axis];};
  for (int i=0;i<count;++i) {
    int prev=(i+count-1)%count,next=(i+1)%count;
    double before=arc[prev+1]-arc[prev],after=arc[i+1]-arc[i];
    for (int axis=0;axis<3;++axis) {
      slope[i][axis]=(value_at(next,axis)-value_at(prev,axis))/(before+after);
      second[i][axis]=2*((value_at(next,axis)-value_at(i,axis))/after-
                         (value_at(i,axis)-value_at(prev,axis))/before)/(before+after);
    }
  }
  Track track;
  track.center_x.resize(samples);track.center_y.resize(samples);
  track.normal_x.resize(samples);track.normal_y.resize(samples);
  track.half_width.resize(samples);track.width_left.resize(samples);track.width_right.resize(samples);
  for (int i=0;i<samples;++i) {
    double s=arc.back()*i/samples;
    int a=std::min(count-1,int(std::upper_bound(arc.begin(),arc.end(),s)-arc.begin())-1);
    int b=(a+1)%count;
    double h=arc[a+1]-arc[a],t=(s-arc[a])/h,t2=t*t,t3=t2*t;
    double tangent[2];
    double smooth_scale=0;
    if(smooth) {
      // Match position, first derivative, and second derivative at every
      // periodic knot. C2 centerline makes its normal C1, avoiding artificial
      // tangent jumps in nonzero-offset paths. The width *scale* is C2 too;
      // actual left/right feasibility limits remain the original linear data.
      for(int axis=0;axis<3;++axis) {
        double q0=value_at(a,axis),q1=h*slope[a][axis],q2=.5*h*h*second[a][axis];
        double A=value_at(b,axis)-q0-q1-q2;
        double B=h*slope[b][axis]-q1-2*q2;
        double C=h*h*second[b][axis]-2*q2;
        double q3=10*A-4*B+.5*C,q4=-15*A+7*B-C,q5=6*A-3*B+.5*C;
        double value=q0+t*(q1+t*(q2+t*(q3+t*(q4+t*q5))));
        double derivative=q1+t*(2*q2+t*(3*q3+t*(4*q4+5*t*q5)));
        if(axis==2)smooth_scale=value;
        else {
          (axis==0?track.center_x:track.center_y)[i]=value;
          tangent[axis]=derivative;
        }
      }
      if(smooth_scale<=0)throw std::runtime_error("nonpositive smooth offset scale");
    }
    else for (int axis=0;axis<2;++axis) {
      double value=(2*t3-3*t2+1)*points[a][axis]+(t3-2*t2+t)*h*slope[a][axis]
                  +(-2*t3+3*t2)*points[b][axis]+(t3-t2)*h*slope[b][axis];
      tangent[axis]=(6*t2-6*t)*points[a][axis]+(3*t2-4*t+1)*h*slope[a][axis]
                    +(-6*t2+6*t)*points[b][axis]+(3*t2-2*t)*h*slope[b][axis];
      (axis==0?track.center_x:track.center_y)[i]=value;
    }
    double norm=std::hypot(tangent[0],tangent[1]);
    if (norm<1e-10) throw std::runtime_error("degenerate track tangent");
    track.normal_x[i]=-tangent[1]/norm;track.normal_y[i]=tangent[0]/norm;
    int wa=a,wb=b;double wt=t;
    if(smooth) {
      wa=std::min(int(raw_points.size())-1,int(std::upper_bound(raw_arc.begin(),raw_arc.end(),s)-raw_arc.begin())-1);
      wb=(wa+1)%raw_points.size();wt=(s-raw_arc[wa])/(raw_arc[wa+1]-raw_arc[wa]);
    }
    track.width_right[i]=(1-wt)*raw_points[wa][2]+wt*raw_points[wb][2];
    track.width_left[i]=(1-wt)*raw_points[wa][3]+wt*raw_points[wb][3];
    track.half_width[i]=smooth?smooth_scale:std::max(track.width_left[i],track.width_right[i]);
  }
  return track;
}
} // namespace
Track load_track_csv(const std::string& path,int samples) {return load_track_impl(path,samples,false);}
Track load_track_csv_smooth(const std::string& path,int samples,double reference_spacing) {
  if(!std::isfinite(reference_spacing) || reference_spacing<0)throw std::invalid_argument("invalid reference spacing");
  return load_track_impl(path,samples,true,reference_spacing);
}
} // namespace racing
