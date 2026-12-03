// Controlled follow-up experiments using the unchanged production evaluators.
#include "racing/cuda_evaluator.hpp"
#include "racing/evolution.hpp"
#include "racing/model.hpp"
#include <algorithm>
#include <chrono>
#include <cmath>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <limits>
#include <random>
#include <stdexcept>
#include <string>

namespace {
using Clock=std::chrono::steady_clock;
double ms(Clock::time_point start) {
  return std::chrono::duration<double,std::milli>(Clock::now()-start).count();
}
struct Options {
  std::string study="operators",mode="ga",track,output;
  int population=8192,samples=4096,controls=32,generations=80,seed=42;
  bool self_test=false,smooth_track=false;
};
Options parse(int argc,char** argv) {
  Options o;
  for(int i=1;i<argc;++i) {
    std::string key=argv[i];
    if(key=="--self-test") {o.self_test=true;continue;}
    if(key=="--smooth-track") {o.smooth_track=true;continue;}
    if(i+1==argc)throw std::invalid_argument("missing option value");
    std::string v=argv[++i];
    if(key=="--study")o.study=v;else if(key=="--mode")o.mode=v;
    else if(key=="--track")o.track=v;else if(key=="--output-prefix")o.output=v;
    else {
      std::size_t used=0;int n=std::stoi(v,&used);
      if(used!=v.size())throw std::invalid_argument("invalid integer");
      if(key=="--population")o.population=n;else if(key=="--samples")o.samples=n;
      else if(key=="--controls")o.controls=n;else if(key=="--generations")o.generations=n;
      else if(key=="--seed")o.seed=n;else throw std::invalid_argument("unknown option: "+key);
    }
  }
  if(o.population<2 || o.population>1000000 || o.samples<16 || o.samples>65536 ||
      o.controls<4 || o.controls>256 || o.generations<0 || o.generations>1000000 || o.seed<0)
    throw std::invalid_argument("numeric option outside supported range");
  if(o.study!="operators" && o.study!="traffic")throw std::invalid_argument("unknown study");
  if(o.study=="operators" && o.mode!="ga" && o.mode!="mutation" && o.mode!="crossover" && o.mode!="random")
    throw std::invalid_argument("unknown operator mode");
  if(o.study=="traffic" && o.mode!="resident" && o.mode!="readback" && o.mode!="roundtrip")
    throw std::invalid_argument("unknown traffic mode");
  if(!o.self_test && (o.track.empty() || o.output.empty()))
    throw std::invalid_argument("--track and --output-prefix are required");
  return o;
}
std::vector<float> initial_population(int p,int k,unsigned seed) {
  std::mt19937 rng(seed);std::uniform_real_distribution<float> u(-.7f,.7f);
  std::vector<float> pop(std::size_t(p)*k);
  for(float& v:pop)v=u(rng);
  std::fill_n(pop.begin(),k,0.f);return pop;
}
// Suppress one operator while preserving the full GA's per-child RNG draws.
// All modes retain one elite; random search draws P-1 fresh U[-.7,.7] controls.
void variant_child(const std::vector<float>& pop,const std::vector<float>& fitness,
    std::vector<float>& next,int p,int k,int child,int best,int generation,unsigned seed,
    const std::string& mode) {
  if(mode=="ga") {
    racing::breed_child(pop.data(),fitness.data(),next.data(),p,k,child,best,generation,seed);return;
  }
  float* dst=next.data()+std::size_t(child)*k;
  if(child==0) {std::copy_n(pop.data()+std::size_t(best)*k,k,dst);return;}
  uint32_t state=seed^(0x9e3779b9u*(uint32_t(child)+1))^(0x85ebca6bu*(uint32_t(generation)+1));
  if(!state)state=1;
  if(mode=="random") {
    for(int g=0;g<k;++g)dst[g]=-.7f+1.4f*racing::random_unit(state);
    return;
  }
  int a=racing::tournament(fitness.data(),p,state),b=racing::tournament(fitness.data(),p,state);
  for(int g=0;g<k;++g) {
    float alpha=-.2f+1.4f*racing::random_unit(state);
    float v=mode=="mutation"?pop[std::size_t(a)*k+g]:
      alpha*pop[std::size_t(a)*k+g]+(1-alpha)*pop[std::size_t(b)*k+g];
    if(racing::random_unit(state)<2.f/k) {
      float u=std::fmax(racing::random_unit(state),1.f/16777216.f);
      float z=std::sqrt(-2*std::log(u))*std::cos(6.283185307179586f*racing::random_unit(state));
      if(mode!="crossover")v+=.12f*z;
    }
    dst[g]=std::fmax(-.98f,std::fmin(.98f,v));
  }
}
struct Result {
  std::vector<float> controls;
  std::vector<double> elapsed;
  std::vector<float> scores;
  double loop_ms=0,setup_ms=0,extra_copy_ms=0;
};
Result execute(const Options& o) {
  auto setup=Clock::now();Result r;
  racing::EvalConfig c;c.samples=o.samples;c.controls=o.controls;c.adaptive=true;
  auto track=o.track.empty()?racing::make_procedural_track(c.samples):
      (o.smooth_track?racing::load_track_csv_smooth(o.track,c.samples):racing::load_track_csv(o.track,c.samples));
  auto pop=initial_population(o.population,c.controls,o.seed);
  std::vector<float> next(pop.size()),fitness,mirror(pop.size());
  racing::CudaEvaluator gpu(track,c,o.population);
  if(o.study=="traffic") {gpu.begin_resident(pop,o.population);gpu.resident_evaluate(o.population);}
  else gpu.evaluate(pop,o.population,fitness);
  r.elapsed.reserve(o.generations+1);r.scores.reserve(o.generations+1);
  r.setup_ms=ms(setup);auto start=Clock::now();
  for(int generation=0;generation<=o.generations;++generation) {
    int best=0;float score;
    if(o.study=="traffic") {
      score=gpu.resident_evaluate(o.population);
      if(o.mode!="resident") {
        auto copy=Clock::now();gpu.resident_download_population(mirror,o.population);
        if(o.mode=="roundtrip")gpu.begin_resident(mirror,o.population);
        r.extra_copy_ms+=ms(copy);
      }
    } else {
      gpu.evaluate(pop,o.population,fitness);
      best=int(std::min_element(fitness.begin(),fitness.end())-fitness.begin());score=fitness[best];
    }
    r.elapsed.push_back(ms(start));r.scores.push_back(score);
    if(generation==o.generations) {
      if(o.study=="traffic")gpu.resident_download_best(r.controls);
      else r.controls.assign(pop.begin()+std::size_t(best)*c.controls,pop.begin()+std::size_t(best+1)*c.controls);
      break;
    }
    if(o.study=="traffic")gpu.resident_evolve(o.population,generation,o.seed);
    else {
      #pragma omp parallel for schedule(static)
      for(int child=0;child<o.population;++child)
        variant_child(pop,fitness,next,o.population,c.controls,child,best,generation,o.seed,o.mode);
      pop.swap(next);
    }
  }
  r.loop_ms=ms(start);return r;
}
void save(const Options& o,const Result& r) {
  std::filesystem::path p(o.output);
  if(!p.parent_path().empty())std::filesystem::create_directories(p.parent_path());
  std::ofstream controls(o.output+".controls.csv");controls<<"control,normalized_offset\n"<<std::setprecision(10);
  for(int i=0;i<o.controls;++i)controls<<i<<','<<r.controls[i]<<'\n';
  std::ofstream history(o.output+".history.csv");history<<"generation,best_fitness,elapsed_ms\n"<<std::setprecision(10);
  for(std::size_t g=0;g<r.scores.size();++g)history<<g<<','<<r.scores[g]<<','<<r.elapsed[g]<<'\n';
}
void self_test() {
  Options o;o.study="traffic";o.mode="resident";o.population=257;o.samples=64;o.generations=3;
  auto baseline=execute(o);
  for(std::string mode:{"readback","roundtrip"}) {
    o.mode=mode;auto trial=execute(o);
    if(trial.controls!=baseline.controls || trial.scores!=baseline.scores)
      throw std::runtime_error("traffic intervention changed the search");
  }
  int p=31,k=32,best=30;std::vector<float> pop(p*k,.25f),fitness(p),next(p*k);
  for(int i=0;i<p;++i)fitness[i]=p-i;
  for(std::string mode:{"ga","mutation","crossover","random"}) {
    int changed=0;
    for(int child=0;child<p;++child)variant_child(pop,fitness,next,p,k,child,best,7,42,mode);
    if(!std::equal(next.begin(),next.begin()+k,pop.begin()+best*k))throw std::runtime_error("elite changed");
    for(float v:next) {
      if(!std::isfinite(v) || std::abs(v)>.980001f)throw std::runtime_error("invalid variant offspring");
      changed+=std::abs(v-.25f)>1e-6f;
    }
    if((mode=="crossover")!=(changed==0))throw std::runtime_error("operator suppression failed");
  }
  std::cout<<"EXPERIMENT_SELF_TEST_PASS traffic_controls_and_histories_exact=1 operator_invariants=1\n";
}
}
int main(int argc,char** argv) {
  try {
    auto o=parse(argc,argv);if(o.self_test){self_test();return 0;}
    auto r=execute(o);save(o,r);
    std::cout<<std::setprecision(10)<<"EXPERIMENT study="<<o.study<<" mode="<<o.mode
      <<" population="<<o.population<<" samples="<<o.samples<<" controls="<<o.controls
      <<" generations="<<o.generations<<" seed="<<o.seed<<" loop_ms="<<r.loop_ms
      <<" setup_ms="<<r.setup_ms<<" extra_copy_ms="<<r.extra_copy_ms
      <<" evaluated="<<std::size_t(o.population)*(o.generations+1)
      <<" best_fitness="<<r.scores.back()<<'\n';return 0;
  } catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
}
