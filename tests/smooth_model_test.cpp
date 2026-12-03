#include "racing/model.hpp"
#include <algorithm>
#include <cmath>
#include <iostream>
#include <stdexcept>
int main() {
  double max_relative=0,max_fit_distance=0;
  for(const char* name:{"berlin_2018","handling_track","modena_2019"}) {
    std::string path=std::string("data/tracks/")+name+".csv";
    auto legacy=racing::load_track_csv(path,16384);
    auto smooth=racing::load_track_csv_smooth(path,16384);
    for(int i=0;i<16384;++i) {
      if(legacy.width_left[i]!=smooth.width_left[i] || legacy.width_right[i]!=smooth.width_right[i])
        throw std::runtime_error("raw road widths changed");
      max_fit_distance=std::max(max_fit_distance,std::hypot(legacy.center_x[i]-smooth.center_x[i],legacy.center_y[i]-smooth.center_y[i]));
      if(smooth.half_width[i]<=0)throw std::runtime_error("invalid offset scale");
    }
    for(int pattern=0;pattern<4;++pattern) {
      racing::EvalConfig c;c.controls=32;c.propagation_passes=64;
      std::vector<float> controls(32);
      for(int k=0;k<32;++k)controls[k]=pattern==0?0.f:.2f*std::sin((pattern+1)*6.283185307179586*k/32);
      double previous=0;
      for(int n:{8192,16384,32768}) {
        c.samples=n;auto track=racing::load_track_csv_smooth(path,n);racing::EvalScratch s;
        racing::evaluate_candidate_cpu(track,controls.data(),c,s);
        double lap=0;
        for(int i=0;i<n;++i)lap+=2*s.segment_length[i]/(s.speed[i]+s.speed[(i+1)%n]);
        if(previous && n==32768) {
          double relative=std::abs(lap/previous-1);max_relative=std::max(max_relative,relative);
          if(relative>.005)throw std::runtime_error("smooth grid convergence exceeds 0.5 percent");
        }
        previous=lap;
      }
    }
  }
  std::cout<<"SMOOTH_MODEL_PASS paths=12 raw_widths_exact=1 max_relative_16k_to_32k="
    <<max_relative<<" max_reference_fit_shift_m="<<max_fit_distance<<'\n';
}
