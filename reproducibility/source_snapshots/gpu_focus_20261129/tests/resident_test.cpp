#include "racing/cuda_evaluator.hpp"
#include "racing/evolution.hpp"
#include <algorithm>
#include <iostream>
#include <stdexcept>
#include <cmath>

int main() {
  racing::EvalConfig config;config.samples=64;config.adaptive=true;
  auto track=racing::make_procedural_track(config.samples);
  for(int n:{31,257,1025,65537}) {
    std::vector<float> pop(std::size_t(n)*config.controls,1.2f),scores;
    std::fill(pop.end()-config.controls,pop.end(),0);
    racing::CudaEvaluator gpu(track,config,n);
    gpu.evaluate(pop,n,scores);
    gpu.begin_resident(pop,n);
    float best=gpu.resident_evaluate(n);
    int id=std::min_element(scores.begin(),scores.end())-scores.begin();
    if(id!=n-1 || best!=scores[id])throw std::runtime_error("best selection / partial reduction block");
    std::vector<float> expected(pop.size()),actual;
    for(int i=0;i<n;++i)racing::breed_child(pop.data(),scores.data(),expected.data(),n,config.controls,i,id,9,20261129);
    gpu.resident_evolve(n,9,20261129);
    gpu.resident_download_population(actual,n);
    float error=0;
    for(std::size_t i=0;i<actual.size();++i) {
      error=std::max(error,std::abs(actual[i]-expected[i]));
      if(!std::isfinite(actual[i]) || std::abs(actual[i])>0.980001f)throw std::runtime_error("invalid offspring");
    }
    if(error>2e-6f)throw std::runtime_error("CPU/GPU breeding mismatch");
    gpu.resident_evaluate(n);
    std::vector<float> controls;gpu.resident_download_best(controls);
    if(controls.size()!=std::size_t(config.controls))throw std::runtime_error("best controls dimensions");
    std::cout<<"RESIDENT_TEST_PASS count="<<n<<" error="<<error<<'\n';
  }
}
