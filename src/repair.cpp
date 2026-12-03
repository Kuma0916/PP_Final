// A common CPU postprocessor, separate from the benchmark/search executable.
#include "racing/model.hpp"
#include <algorithm>
#include <chrono>
#include <cmath>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <stdexcept>

int main(int argc,char**argv) {
  try {
    if (argc<4) throw std::runtime_error("usage: repair TRACK CONTROLS OUTPUT_PREFIX [save-path] [--smooth-track] [--samples N]");
    bool smooth=false,save_path=false;int samples=4096;
    for(int i=4;i<argc;++i) {
      if(std::string(argv[i])=="--smooth-track")smooth=true;
      else if(std::string(argv[i])=="save-path")save_path=true;
      else if(std::string(argv[i])=="--samples" && i+1<argc)samples=std::stoi(argv[++i]);
      else throw std::runtime_error("unknown repair option");
    }
    auto start=std::chrono::steady_clock::now();
    std::ifstream f(argv[2]);if(!f)throw std::runtime_error("cannot read controls");
    std::string line;std::getline(f,line);std::vector<float> controls;
    while(std::getline(f,line))controls.push_back(std::stof(line.substr(line.find(',')+1)));
    racing::EvalConfig config;config.controls=controls.size();config.samples=samples;config.propagation_passes=64;
    if(samples<16 || samples>65536)throw std::runtime_error("invalid repair sample count");
    if(config.controls<4)throw std::runtime_error("invalid controls count");
    auto track=smooth?racing::load_track_csv_smooth(argv[1],config.samples):racing::load_track_csv(argv[1],config.samples);
    racing::EvalScratch scratch;
    racing::evaluate_candidate_cpu(track,controls.data(),config,scratch);
    double scale=1;
    for(int i=0;i<config.samples;++i) {
      double offset=(scratch.path_x[i]-track.center_x[i])*track.normal_x[i]
                   +(scratch.path_y[i]-track.center_y[i])*track.normal_y[i];
      double width=(offset>=0?track.width_left[i]:track.width_right[i])-config.safety_margin;
      if(width<=0)throw std::runtime_error("margin leaves no centerline corridor");
      if(std::abs(offset)>width)scale=std::min(scale,width/std::abs(offset));
    }
    if(scale<1)scale*=1-1e-5;
    for(auto& v:controls)v*=scale;
    float fitness=racing::evaluate_candidate_cpu(track,controls.data(),config,scratch);
    double excess=0,lap=0;
    for(int i=0;i<config.samples;++i) {
      int j=(i+1)%config.samples;
      double offset=(scratch.path_x[i]-track.center_x[i])*track.normal_x[i]
                   +(scratch.path_y[i]-track.center_y[i])*track.normal_y[i];
      excess=std::max({excess,offset-track.width_left[i]+config.safety_margin,
                            -offset-track.width_right[i]+config.safety_margin});
      lap+=2*scratch.segment_length[i]/(scratch.speed[i]+scratch.speed[j]);
    }
    double ms=std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-start).count();
    std::filesystem::path prefix(argv[3]);
    if(!prefix.parent_path().empty())std::filesystem::create_directories(prefix.parent_path());
    std::ofstream out(prefix.string()+".controls.csv");out<<"control,normalized_offset\n"<<std::setprecision(10);
    for(int i=0;i<config.controls;++i)out<<i<<','<<controls[i]<<'\n';
    if(save_path) {
      std::ofstream path(prefix.string()+".path.csv");
      path<<"sample,center_x,center_y,left_x,left_y,right_x,right_y,path_x,path_y,speed\n"<<std::setprecision(10);
      for(int i=0;i<config.samples;++i)path<<i<<','<<track.center_x[i]<<','<<track.center_y[i]<<','
        <<track.center_x[i]+track.width_left[i]*track.normal_x[i]<<','
        <<track.center_y[i]+track.width_left[i]*track.normal_y[i]<<','
        <<track.center_x[i]-track.width_right[i]*track.normal_x[i]<<','
        <<track.center_y[i]-track.width_right[i]*track.normal_y[i]<<','
        <<scratch.path_x[i]<<','<<scratch.path_y[i]<<','<<scratch.speed[i]<<'\n';
    }
    std::cout<<std::setprecision(10)<<"REPAIR scale="<<scale<<" lap_seconds="<<lap
             <<" fitness="<<fitness<<" boundary_excess_m="<<excess<<" repair_ms="<<ms<<'\n';
    return excess>1e-4 || !std::isfinite(lap) ? 1:0;
  }catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
}
