#include "racing/model.hpp"
#include <algorithm>
#include <array>
#include <cmath>
#include <fstream>
#include <sstream>
#include <stdexcept>

namespace racing {
Track load_track_csv(const std::string& path, int samples) {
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
  const int count=static_cast<int>(points.size());
  if (count<4) throw std::runtime_error("track requires at least four distinct points");
  std::vector<double> arc(count+1,0);
  for (int i=0;i<count;++i) {
    int j=(i+1)%count;
    arc[i+1]=arc[i]+std::hypot(points[j][0]-points[i][0],points[j][1]-points[i][1]);
  }
  // Periodic cubic Hermite interpolation in cumulative raw chord length.
  std::vector<std::array<double,2>> slope(count);
  for (int i=0;i<count;++i) {
    int prev=(i+count-1)%count,next=(i+1)%count;
    double before=arc[prev+1]-arc[prev],after=arc[i+1]-arc[i];
    for (int axis=0;axis<2;++axis) slope[i][axis]=(points[next][axis]-points[prev][axis])/(before+after);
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
    for (int axis=0;axis<2;++axis) {
      double value=(2*t3-3*t2+1)*points[a][axis]+(t3-2*t2+t)*h*slope[a][axis]
                  +(-2*t3+3*t2)*points[b][axis]+(t3-t2)*h*slope[b][axis];
      tangent[axis]=(6*t2-6*t)*points[a][axis]+(3*t2-4*t+1)*h*slope[a][axis]
                    +(-6*t2+6*t)*points[b][axis]+(3*t2-2*t)*h*slope[b][axis];
      (axis==0?track.center_x:track.center_y)[i]=value;
    }
    double norm=std::hypot(tangent[0],tangent[1]);
    if (norm<1e-10) throw std::runtime_error("degenerate track tangent");
    track.normal_x[i]=-tangent[1]/norm;track.normal_y[i]=tangent[0]/norm;
    track.width_right[i]=(1-t)*points[a][2]+t*points[b][2];
    track.width_left[i]=(1-t)*points[a][3]+t*points[b][3];
    track.half_width[i]=std::max(track.width_left[i],track.width_right[i]);
  }
  return track;
}
} // namespace racing
