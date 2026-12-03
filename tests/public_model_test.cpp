#include "racing/model.hpp"
#include <cmath>
#include <iostream>
#include <random>
#include <stdexcept>

int main() {
  int checked=0,min_passes=100,max_passes=0;
  std::mt19937 rng(20261128);
  std::uniform_real_distribution<float> random(-0.9f,0.9f);
  for (const char* name : {"berlin_2018","handling_track","modena_2019"}) {
    for (int n : {256,1024}) {
      racing::EvalConfig fixed;fixed.samples=n;fixed.propagation_passes=64;
      auto adaptive=fixed;adaptive.propagation_passes=16;adaptive.adaptive=true;
      auto track=racing::load_track_csv(std::string("data/tracks/")+name+".csv",n);
      for (int candidate=0;candidate<17;++candidate) {
        std::vector<float> controls(fixed.controls);
        for (auto& v:controls)v=random(rng);
        racing::EvalScratch a,b;
        float f=racing::evaluate_candidate_cpu(track,controls.data(),fixed,a);
        float g=racing::evaluate_candidate_cpu(track,controls.data(),adaptive,b);
        if (f!=g || a.speed!=b.speed) throw std::runtime_error("adaptive/64-sweep mismatch");
        min_passes=std::min(min_passes,b.passes_used);max_passes=std::max(max_passes,b.passes_used);
        for (int i=0;i<n;++i) {
          int j=(i+1)%n;
          float dv=b.speed[j]*b.speed[j]-b.speed[i]*b.speed[i];
          if (dv>2*adaptive.acceleration*b.segment_length[i]+0.005f ||
              -dv>2*adaptive.braking*b.segment_length[i]+0.005f)
            throw std::runtime_error("closed-loop physical constraint");
        }
        ++checked;
      }
    }
  }
  std::cout<<"PUBLIC_MODEL_TEST_PASS candidates="<<checked<<" min_sweeps="<<min_passes
           <<" max_sweeps="<<max_passes<<" exact_64_sweep_agreement=1\n";
}
