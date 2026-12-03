#pragma once

#include "racing/model.hpp"

#include <memory>
#include <string>
#include <vector>

namespace racing {

struct CudaTiming {
  float host_to_device_ms = 0.0f;
  float kernel_ms = 0.0f;
  float device_to_host_ms = 0.0f;
};

class CudaEvaluator {
 public:
  CudaEvaluator(const Track& track, const EvalConfig& config,
                int max_population, bool sample_major = false);
  ~CudaEvaluator();
  CudaEvaluator(const CudaEvaluator&) = delete;
  CudaEvaluator& operator=(const CudaEvaluator&) = delete;

  void evaluate(const std::vector<float>& population, int population_size,
                std::vector<float>& fitness);
  void begin_resident(const std::vector<float>& population, int population_size);
  float resident_evaluate(int population_size);
  void resident_evolve(int population_size, int generation, unsigned seed);
  void resident_download_best(std::vector<float>& controls);
  void resident_download_population(std::vector<float>& population, int population_size);
  [[nodiscard]] CudaTiming last_timing() const;
  [[nodiscard]] static bool runtime_available(std::string* reason = nullptr);

 private:
  struct Impl;
  std::unique_ptr<Impl> impl_;
  void launch_evaluation(int population_size);
};

}  // namespace racing
