#include "racing/model.hpp"
#include <algorithm>
#include <cmath>
#include <iostream>
#include <random>
#include <stdexcept>

void require(bool condition, const char* message) {
  if (!condition) throw std::runtime_error(message);
}

int main() {
  racing::EvalConfig c;
  racing::EvalScratch scratch;
  std::vector<float> controls(c.controls, 0);
  auto circle = racing::make_procedural_track(c.samples);
  constexpr float radius = 50, pi = 3.14159265358979323846f;
  for (int i=0; i<c.samples; ++i) {
    float t=2*pi*i/c.samples;
    circle.center_x[i]=radius*std::cos(t);
    circle.center_y[i]=radius*std::sin(t);
    circle.normal_x[i]=-std::cos(t);
    circle.normal_y[i]=-std::sin(t);
  }
  float measured = racing::evaluate_candidate_cpu(circle, controls.data(), c, scratch);
  float expected = 2*pi*radius/std::sqrt(c.friction*c.gravity*radius);
  require(std::abs(measured/expected-1)<0.0003f, "circle analytical lap time");
  for (float v : scratch.speed)
    require(std::abs(v/std::sqrt(c.friction*c.gravity*radius)-1)<0.001f,
            "circle lateral speed");
  auto track = racing::make_procedural_track(c.samples);
  std::mt19937 rng(123);
  std::uniform_real_distribution<float> random(-0.9f,0.9f);
  std::vector<float> population(73*c.controls);
  for (auto& x:population) x=random(rng);
  std::vector<float> serial, parallel;
  racing::evaluate_population_cpu(track,population,73,c,serial);
  racing::evaluate_population_openmp(track,population,73,c,parallel);
  require(serial==parallel,"OpenMP exact agreement");
  for (int k=0;k<73;++k) {
    float score=racing::evaluate_candidate_cpu(track,population.data()+k*c.controls,c,scratch);
    require(std::isfinite(score),"finite score");
    for (int i=0;i<c.samples;++i) {
      int j=(i+1)%c.samples;
      float dv=scratch.speed[j]*scratch.speed[j]-scratch.speed[i]*scratch.speed[i];
      require(dv<=2*c.acceleration*scratch.segment_length[i]+0.005f,"acceleration including seam");
      require(-dv<=2*c.braking*scratch.segment_length[i]+0.005f,"braking including seam");
    }
    auto longer=c; longer.propagation_passes=64;
    float reference=racing::evaluate_candidate_cpu(track,population.data()+k*c.controls,longer,scratch);
    require(std::abs(score-reference)<1e-5f,"propagation convergence");
  }
  float previous=0;
  for (int samples : {256,1024,4096}) {
    auto dense=c; dense.samples=samples;
    auto dense_track=racing::make_procedural_track(samples);
    float lap=racing::evaluate_candidate_cpu(dense_track,controls.data(),dense,scratch);
    if (previous>0) require(std::abs(lap-previous)<0.02f,"dense centerline stability");
    previous=lap;
  }
  std::cout<<"MODEL_TEST_PASS circle_measured="<<measured<<" circle_expected="<<expected
           <<" random_paths=73 OpenMP_exact=1 seam_constraints=1 convergence=1\n";
}
