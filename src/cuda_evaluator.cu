#include "racing/cuda_evaluator.hpp"
#include "racing/evolution.hpp"

#include <cuda_runtime.h>
#include <math_constants.h>
#include <utility>

#include <sstream>
#include <stdexcept>

namespace racing {
namespace {

void check_cuda(cudaError_t status, const char* operation) {
  if (status != cudaSuccess) {
    std::ostringstream message;
    message << operation << ": " << cudaGetErrorString(status);
    throw std::runtime_error(message.str());
  }
}

__device__ int wrap_index_device(int i, int n) {
  i %= n;
  return i < 0 ? i + n : i;
}

__device__ double catmull_rom_device(double p0, double p1, double p2, double p3,
                                    double t) {
  const double t2 = t * t;
  const double t3 = t2 * t;
  return 0.5f * ((2.0f * p1) + (-p0 + p2) * t +
                 (2.0f * p0 - 5.0f * p1 + 4.0f * p2 - p3) * t2 +
                 (-p0 + 3.0f * p1 - 3.0f * p2 + p3) * t3);
}

__device__ double interpolated_offset_device(const float* controls,
                                            int control_count, int sample,
                                            int sample_count) {
  const double u = static_cast<double>(sample) * control_count / sample_count;
  const int base = static_cast<int>(floor(u));
  const double t = u - base;
  return catmull_rom_device(
      controls[wrap_index_device(base - 1, control_count)],
      controls[wrap_index_device(base, control_count)],
      controls[wrap_index_device(base + 1, control_count)],
      controls[wrap_index_device(base + 2, control_count)], t);
}

template<bool SampleMajor>
__global__ void evaluate_kernel(
    const double* center_x, const double* center_y, const double* normal_x,
    const double* normal_y, const double* half_width, const double* width_left,
    const double* width_right, const float* population,
    double* work_x, double* work_y, float* work_speed, float* work_segment,
    float* fitness, int population_size, EvalConfig config) {
  const int candidate = blockIdx.x * blockDim.x + threadIdx.x;
  if (candidate >= population_size) return;

  const int n = config.samples;
  const float* controls = population + candidate * config.controls;
  const int stride = SampleMajor ? population_size : 1;
  const std::size_t start = SampleMajor ? candidate : static_cast<std::size_t>(candidate)*n;
  double* path_x = work_x + start;
  double* path_y = work_y + start;
  float* speed = work_speed + start;
  float* segment = work_segment + start;
  float penalty = 0.0f;

  for (int i = 0; i < n; ++i) {
    const double normalized = interpolated_offset_device(
        controls, config.controls, i, n);
    const double offset = normalized * half_width[i];
    const double excess = fmax(fmax(offset-width_left[i]+config.safety_margin,
                                    -offset-width_right[i]+config.safety_margin),0.0);
    penalty += config.violation_penalty * excess * excess;
    path_x[i * stride] = center_x[i] + offset * normal_x[i];
    path_y[i * stride] = center_y[i] + offset * normal_y[i];
  }

  for (int i = 0; i < n; ++i) {
    const int next = (i + 1) % n;
    const double dx = path_x[next * stride] - path_x[i * stride];
    const double dy = path_y[next * stride] - path_y[i * stride];
    segment[i * stride] = sqrt(dx * dx + dy * dy);
    if (segment[i * stride] < 1e-3f) penalty += config.violation_penalty;
  }

  for (int i = 0; i < n; ++i) {
    const int prev = wrap_index_device(i - 1, n);
    const int next = (i + 1) % n;
    const double ax = path_x[i * stride] - path_x[prev * stride];
    const double ay = path_y[i * stride] - path_y[prev * stride];
    const double bx = path_x[next * stride] - path_x[i * stride];
    const double by = path_y[next * stride] - path_y[i * stride];
    const double chord_x = path_x[next * stride] - path_x[prev * stride];
    const double chord_y = path_y[next * stride] - path_y[prev * stride];
    const double a = sqrt(ax * ax + ay * ay);
    const double b = sqrt(bx * bx + by * by);
    const double c = sqrt(chord_x * chord_x + chord_y * chord_y);
    const double curvature = 2.0f * fabs(ax * by - ay * bx) /
                            fmax(a * b * c, 1e-8);
    const float lateral_limit = sqrtf(config.friction * config.gravity /
                                      fmax(curvature, 1e-6));
    speed[i * stride] = fminf(config.max_speed, lateral_limit);
  }

  for (int pass = 0; pass < config.propagation_passes; ++pass) {
    bool changed=false;
    for (int i = 0; i < n; ++i) {
      const int next = (i + 1) % n;
      const float reachable = sqrtf(speed[i * stride] * speed[i * stride] +
                                    2.0f * config.acceleration * segment[i * stride]);
      float updated=fminf(speed[next * stride], reachable);
      changed |= updated < speed[next * stride];
      speed[next * stride] = updated;
    }
    for (int i = n - 1; i >= 0; --i) {
      const int next = (i + 1) % n;
      const float brakeable = sqrtf(speed[next * stride] * speed[next * stride] +
                                    2.0f * config.braking * segment[i * stride]);
      float updated=fminf(speed[i * stride], brakeable);
      changed |= updated < speed[i * stride];
      speed[i * stride] = updated;
    }
    if (config.adaptive && !changed) break;
  }

  float lap_time = 0.0f;
  for (int i = 0; i < n; ++i) {
    const int next = (i + 1) % n;
    lap_time += 2.0f * segment[i * stride] / fmaxf(speed[i * stride] + speed[next * stride], 1e-5f);
  }
  fitness[candidate] = lap_time + penalty;
}

__global__ void best_kernel(const float* scores,const int* ids,int count,float* out,int* out_ids) {
  __shared__ float values[256];__shared__ int indices[256];
  int lane=threadIdx.x;
  int i=blockIdx.x*blockDim.x+lane;
  float v=i<count?scores[i]:CUDART_INF_F;
  int index=i<count?(ids?ids[i]:i):2147483647;
  values[lane]=v;indices[lane]=index;__syncthreads();
  for(int step=128;step;step>>=1) {
    if(lane<step) {
      float other=values[lane+step];int oi=indices[lane+step];
      if(other<values[lane] || (other==values[lane] && oi<indices[lane])) {
        values[lane]=other;indices[lane]=oi;
      }
    }
    __syncthreads();
  }
  if(lane==0){out[blockIdx.x]=values[0];out_ids[blockIdx.x]=indices[0];}
}
__global__ void final_best_kernel(const float* values,const int* indices,int count,float* best,int* best_id) {
  __shared__ float v[256];__shared__ int idx[256];
  int t=threadIdx.x;v[t]=CUDART_INF_F;idx[t]=2147483647;
  for(int i=t;i<count;i+=256)
    if(values[i]<v[t] || (values[i]==v[t] && indices[i]<idx[t])){v[t]=values[i];idx[t]=indices[i];}
  __syncthreads();
  for(int s=128;s;s>>=1){
    if(t<s && (v[t+s]<v[t] || (v[t+s]==v[t] && idx[t+s]<idx[t]))){v[t]=v[t+s];idx[t]=idx[t+s];}
    __syncthreads();
  }
  if(t==0){*best=v[0];*best_id=idx[0];}
}
__global__ void breed_kernel(const float* pop,const float* fitness,float* output,
    int count,int controls,const int* best,int generation,unsigned seed) {
  int child=blockIdx.x*blockDim.x+threadIdx.x;
  if(child<count)breed_child(pop,fitness,output,count,controls,child,*best,generation,seed);
}

}  // namespace

struct CudaEvaluator::Impl {
  EvalConfig config;
  int max_population = 0;
  bool sample_major = false;
  double* center_x = nullptr;
  double* center_y = nullptr;
  double* normal_x = nullptr;
  double* normal_y = nullptr;
  double* half_width = nullptr;
  double* width_left = nullptr;
  double* width_right = nullptr;
  float* population = nullptr;
  double* work_x = nullptr;
  double* work_y = nullptr;
  float* work_speed = nullptr;
  float* work_segment = nullptr;
  float* fitness = nullptr;
  float* next_population = nullptr;
  float* block_values = nullptr;
  int* block_indices = nullptr;
  float* best_value = nullptr;
  int* best_index = nullptr;
  cudaEvent_t start{};
  cudaEvent_t after_h2d{};
  cudaEvent_t after_kernel{};
  cudaEvent_t finish{};
  CudaTiming timing;
};

CudaEvaluator::CudaEvaluator(const Track& track, const EvalConfig& config,
                             int max_population, bool sample_major)
    : impl_(std::make_unique<Impl>()) {
  if (max_population < 1 || track.size() != static_cast<std::size_t>(config.samples)) {
    throw std::invalid_argument("invalid CUDA evaluator dimensions");
  }
  std::string reason;
  if (!runtime_available(&reason)) {
    throw std::runtime_error("CUDA runtime unavailable: " + reason);
  }

  impl_->config = config;
  impl_->max_population = max_population;
  impl_->sample_major = sample_major;
  const std::size_t track_bytes = config.samples * sizeof(double);
  const std::size_t population_bytes =
      static_cast<std::size_t>(max_population) * config.controls * sizeof(float);
  const std::size_t work_bytes =
      static_cast<std::size_t>(max_population) * config.samples * sizeof(float);

  try {
    check_cuda(cudaMalloc(&impl_->center_x, track_bytes), "cudaMalloc center_x");
    check_cuda(cudaMalloc(&impl_->center_y, track_bytes), "cudaMalloc center_y");
    check_cuda(cudaMalloc(&impl_->normal_x, track_bytes), "cudaMalloc normal_x");
    check_cuda(cudaMalloc(&impl_->normal_y, track_bytes), "cudaMalloc normal_y");
    check_cuda(cudaMalloc(&impl_->half_width, track_bytes), "cudaMalloc half_width");
    check_cuda(cudaMalloc(&impl_->width_left, track_bytes), "cudaMalloc width_left");
    check_cuda(cudaMalloc(&impl_->width_right, track_bytes), "cudaMalloc width_right");
    check_cuda(cudaMalloc(&impl_->population, population_bytes), "cudaMalloc population");
    check_cuda(cudaMalloc(&impl_->work_x, work_bytes * 2), "cudaMalloc work_x");
    check_cuda(cudaMalloc(&impl_->work_y, work_bytes * 2), "cudaMalloc work_y");
    check_cuda(cudaMalloc(&impl_->work_speed, work_bytes), "cudaMalloc work_speed");
    check_cuda(cudaMalloc(&impl_->work_segment, work_bytes), "cudaMalloc work_segment");
    check_cuda(cudaMalloc(&impl_->fitness,
                          static_cast<std::size_t>(max_population) * sizeof(float)),
               "cudaMalloc fitness");
    check_cuda(cudaMemcpy(impl_->center_x, track.center_x.data(), track_bytes,
                          cudaMemcpyHostToDevice), "copy center_x");
    check_cuda(cudaMemcpy(impl_->center_y, track.center_y.data(), track_bytes,
                          cudaMemcpyHostToDevice), "copy center_y");
    check_cuda(cudaMemcpy(impl_->normal_x, track.normal_x.data(), track_bytes,
                          cudaMemcpyHostToDevice), "copy normal_x");
    check_cuda(cudaMemcpy(impl_->normal_y, track.normal_y.data(), track_bytes,
                          cudaMemcpyHostToDevice), "copy normal_y");
    check_cuda(cudaMemcpy(impl_->half_width, track.half_width.data(), track_bytes,
                          cudaMemcpyHostToDevice), "copy half_width");
    check_cuda(cudaMemcpy(impl_->width_left, track.width_left.data(), track_bytes,
                          cudaMemcpyHostToDevice), "copy width_left");
    check_cuda(cudaMemcpy(impl_->width_right, track.width_right.data(), track_bytes,
                          cudaMemcpyHostToDevice), "copy width_right");
    check_cuda(cudaEventCreate(&impl_->start), "create start event");
    check_cuda(cudaEventCreate(&impl_->after_h2d), "create h2d event");
    check_cuda(cudaEventCreate(&impl_->after_kernel), "create kernel event");
    check_cuda(cudaEventCreate(&impl_->finish), "create finish event");
  } catch (...) {
    cudaFree(impl_->center_x);
    cudaFree(impl_->center_y);
    cudaFree(impl_->normal_x);
    cudaFree(impl_->normal_y);
    cudaFree(impl_->half_width);
    cudaFree(impl_->width_left);
    cudaFree(impl_->width_right);
    cudaFree(impl_->population);
    cudaFree(impl_->work_x);
    cudaFree(impl_->work_y);
    cudaFree(impl_->work_speed);
    cudaFree(impl_->work_segment);
    cudaFree(impl_->fitness);
    throw;
  }
}

CudaEvaluator::~CudaEvaluator() {
  if (!impl_) return;
  cudaEventDestroy(impl_->start);
  cudaEventDestroy(impl_->after_h2d);
  cudaEventDestroy(impl_->after_kernel);
  cudaEventDestroy(impl_->finish);
  cudaFree(impl_->center_x);
  cudaFree(impl_->center_y);
  cudaFree(impl_->normal_x);
  cudaFree(impl_->normal_y);
  cudaFree(impl_->half_width);
  cudaFree(impl_->width_left);
  cudaFree(impl_->width_right);
  cudaFree(impl_->population);
  cudaFree(impl_->work_x);
  cudaFree(impl_->work_y);
  cudaFree(impl_->work_speed);
  cudaFree(impl_->work_segment);
  cudaFree(impl_->fitness);
  cudaFree(impl_->next_population);cudaFree(impl_->block_values);cudaFree(impl_->block_indices);
  cudaFree(impl_->best_value);cudaFree(impl_->best_index);
}

void CudaEvaluator::evaluate(const std::vector<float>& population,
                             int population_size,
                             std::vector<float>& fitness) {
  if (population_size < 1 || population_size > impl_->max_population ||
      population.size() !=
          static_cast<std::size_t>(population_size * impl_->config.controls)) {
    throw std::invalid_argument("invalid CUDA population dimensions");
  }
  fitness.resize(population_size);
  const std::size_t population_bytes =
      population.size() * sizeof(float);
  const std::size_t fitness_bytes =
      static_cast<std::size_t>(population_size) * sizeof(float);

  check_cuda(cudaEventRecord(impl_->start), "record start event");
  check_cuda(cudaMemcpyAsync(impl_->population, population.data(), population_bytes,
                             cudaMemcpyHostToDevice), "copy population");
  check_cuda(cudaEventRecord(impl_->after_h2d), "record h2d event");

  launch_evaluation(population_size);
  check_cuda(cudaGetLastError(), "launch evaluate_kernel");
  check_cuda(cudaEventRecord(impl_->after_kernel), "record kernel event");
  check_cuda(cudaMemcpyAsync(fitness.data(), impl_->fitness, fitness_bytes,
                             cudaMemcpyDeviceToHost), "copy fitness");
  check_cuda(cudaEventRecord(impl_->finish), "record finish event");
  check_cuda(cudaEventSynchronize(impl_->finish), "synchronize evaluation");
  check_cuda(cudaEventElapsedTime(&impl_->timing.host_to_device_ms, impl_->start,
                                  impl_->after_h2d), "time h2d");
  check_cuda(cudaEventElapsedTime(&impl_->timing.kernel_ms, impl_->after_h2d,
                                  impl_->after_kernel), "time kernel");
  check_cuda(cudaEventElapsedTime(&impl_->timing.device_to_host_ms,
                                  impl_->after_kernel, impl_->finish), "time d2h");
}

void CudaEvaluator::launch_evaluation(int population_size) {
  constexpr int block_size = 128;
  const int blocks = (population_size + block_size - 1) / block_size;
  if (impl_->sample_major) {
    evaluate_kernel<true><<<blocks, block_size>>>(
        impl_->center_x, impl_->center_y, impl_->normal_x, impl_->normal_y,
        impl_->half_width, impl_->width_left, impl_->width_right, impl_->population,
        impl_->work_x, impl_->work_y, impl_->work_speed, impl_->work_segment,
        impl_->fitness, population_size, impl_->config);
  } else {
    evaluate_kernel<false><<<blocks, block_size>>>(
        impl_->center_x, impl_->center_y, impl_->normal_x, impl_->normal_y,
        impl_->half_width, impl_->width_left, impl_->width_right, impl_->population,
        impl_->work_x, impl_->work_y, impl_->work_speed, impl_->work_segment,
        impl_->fitness, population_size, impl_->config);
  }
}

void CudaEvaluator::begin_resident(const std::vector<float>& population,int count) {
  if(count<1 || count>impl_->max_population || population.size()!=std::size_t(count)*impl_->config.controls)
    throw std::invalid_argument("invalid resident dimensions");
  if(!impl_->next_population) {
    std::size_t bytes=std::size_t(impl_->max_population)*impl_->config.controls*sizeof(float);
    int blocks=(impl_->max_population+255)/256;
    check_cuda(cudaMalloc(&impl_->next_population,bytes),"resident next");
    check_cuda(cudaMalloc(&impl_->block_values,blocks*sizeof(float)),"resident values");
    check_cuda(cudaMalloc(&impl_->block_indices,blocks*sizeof(int)),"resident ids");
    check_cuda(cudaMalloc(&impl_->best_value,sizeof(float)),"resident best");
    check_cuda(cudaMalloc(&impl_->best_index,sizeof(int)),"resident best id");
  }
  check_cuda(cudaMemcpy(impl_->population,population.data(),population.size()*sizeof(float),cudaMemcpyHostToDevice),"resident upload");
}
float CudaEvaluator::resident_evaluate(int count) {
  if(!impl_->next_population || count<1 || count>impl_->max_population)throw std::invalid_argument("resident not initialized");
  check_cuda(cudaEventRecord(impl_->start),"resident start");
  launch_evaluation(count);
  check_cuda(cudaEventRecord(impl_->after_kernel),"resident kernel end");
  int blocks=(count+255)/256;
  best_kernel<<<blocks,256>>>(impl_->fitness,nullptr,count,impl_->block_values,impl_->block_indices);
  final_best_kernel<<<1,256>>>(impl_->block_values,impl_->block_indices,blocks,impl_->best_value,impl_->best_index);
  check_cuda(cudaGetLastError(),"resident reduction");
  float value;
  check_cuda(cudaMemcpy(&value,impl_->best_value,sizeof(float),cudaMemcpyDeviceToHost),"resident scalar readback");
  check_cuda(cudaEventRecord(impl_->finish),"resident finish");
  check_cuda(cudaEventSynchronize(impl_->finish),"resident finish sync");
  check_cuda(cudaEventElapsedTime(&impl_->timing.kernel_ms,impl_->start,impl_->after_kernel),"resident kernel time");
  impl_->timing.host_to_device_ms=0;
  check_cuda(cudaEventElapsedTime(&impl_->timing.device_to_host_ms,impl_->after_kernel,impl_->finish),"resident reduction and scalar time");
  return value;
}
void CudaEvaluator::resident_evolve(int count,int generation,unsigned seed) {
  breed_kernel<<<(count+127)/128,128>>>(impl_->population,impl_->fitness,impl_->next_population,
      count,impl_->config.controls,impl_->best_index,generation,seed);
  check_cuda(cudaGetLastError(),"resident breed");
  std::swap(impl_->population,impl_->next_population);
}
void CudaEvaluator::resident_download_best(std::vector<float>& controls) {
  int best;
  check_cuda(cudaMemcpy(&best,impl_->best_index,sizeof(int),cudaMemcpyDeviceToHost),"best index readback");
  controls.resize(impl_->config.controls);
  check_cuda(cudaMemcpy(controls.data(),impl_->population+std::size_t(best)*impl_->config.controls,
      controls.size()*sizeof(float),cudaMemcpyDeviceToHost),"best controls readback");
}
void CudaEvaluator::resident_download_population(std::vector<float>& pop,int count) {
  pop.resize(std::size_t(count)*impl_->config.controls);
  check_cuda(cudaMemcpy(pop.data(),impl_->population,pop.size()*sizeof(float),cudaMemcpyDeviceToHost),"population readback");
}

CudaTiming CudaEvaluator::last_timing() const { return impl_->timing; }

bool CudaEvaluator::runtime_available(std::string* reason) {
  int count = 0;
  const cudaError_t status = cudaGetDeviceCount(&count);
  if (status != cudaSuccess) {
    if (reason) *reason = cudaGetErrorString(status);
    return false;
  }
  if (count < 1) {
    if (reason) *reason = "no CUDA device found";
    return false;
  }
  cudaDeviceProp properties{};
  const cudaError_t property_status = cudaGetDeviceProperties(&properties, 0);
  if (property_status != cudaSuccess) {
    if (reason) *reason = cudaGetErrorString(property_status);
    return false;
  }
  if (reason) {
    std::ostringstream description;
    description << properties.name << " (compute capability " << properties.major
                << '.' << properties.minor << ')';
    *reason = description.str();
  }
  return true;
}

}  // namespace racing
