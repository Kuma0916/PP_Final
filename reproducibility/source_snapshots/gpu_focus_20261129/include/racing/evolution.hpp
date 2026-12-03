#pragma once
#include <cstdint>
#include <cstddef>
#include <cmath>

#ifdef __CUDACC__
#define RACING_HD __host__ __device__
#else
#define RACING_HD
#endif
namespace racing {
// Identical stateless per-(generation, child) streams on CPU and GPU. This
// removes execution-order dependence without a pre-parallelized RNG library.
RACING_HD inline uint32_t random_bits(uint32_t& state) {
  state ^= state << 13; state ^= state >> 17; state ^= state << 5;
  return state;
}
RACING_HD inline float random_unit(uint32_t& state) {
  return (random_bits(state) >> 8) * (1.0f / 16777216.0f);
}
RACING_HD inline int tournament(const float* fitness, int count, uint32_t& state) {
  int best=random_bits(state)%count;
  for(int j=1;j<4;++j) {
    int c=random_bits(state)%count;
    if(fitness[c]<fitness[best])best=c;
  }
  return best;
}
RACING_HD inline void breed_child(const float* population,const float* fitness,
    float* output,int count,int controls,int child,int best,int generation,uint32_t seed) {
  const float* elite=population+static_cast<std::size_t>(best)*controls;
  float* dst=output+static_cast<std::size_t>(child)*controls;
  if(child==0) {for(int g=0;g<controls;++g)dst[g]=elite[g];return;}
  uint32_t state=seed ^ (0x9e3779b9u*(uint32_t(child)+1)) ^ (0x85ebca6bu*(uint32_t(generation)+1));
  if(!state)state=1;
  int a=tournament(fitness,count,state),b=tournament(fitness,count,state);
  for(int g=0;g<controls;++g) {
    float alpha=-0.2f+1.4f*random_unit(state);
    float v=alpha*population[static_cast<std::size_t>(a)*controls+g]+
            (1-alpha)*population[static_cast<std::size_t>(b)*controls+g];
    if(random_unit(state)<2.0f/controls) {
      float u=fmaxf(random_unit(state),1.0f/16777216.0f);
      float z=sqrtf(-2*logf(u))*cosf(6.283185307179586f*random_unit(state));
      v+=0.12f*z;
    }
    dst[g]=fmaxf(-0.98f,fminf(0.98f,v));
  }
}
} // namespace racing
#undef RACING_HD
