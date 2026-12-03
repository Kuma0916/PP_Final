#include "racing/cuda_evaluator.hpp"

#include <stdexcept>

namespace racing {

struct CudaEvaluator::Impl {};

CudaEvaluator::CudaEvaluator(const Track&, const EvalConfig&, int, bool)
    : impl_(std::make_unique<Impl>()) {
  throw std::runtime_error(
      "this binary was built without CUDA; run `make cuda` and use racing_ga_cuda");
}

CudaEvaluator::~CudaEvaluator() = default;

void CudaEvaluator::evaluate(const std::vector<float>&, int,
                             std::vector<float>&) {
  throw std::runtime_error("CUDA backend is unavailable in the CPU build");
}

CudaTiming CudaEvaluator::last_timing() const { return {}; }
void CudaEvaluator::begin_resident(const std::vector<float>&,int) {throw std::runtime_error("CUDA unavailable");}
float CudaEvaluator::resident_evaluate(int) {throw std::runtime_error("CUDA unavailable");}
void CudaEvaluator::resident_evolve(int,int,unsigned) {throw std::runtime_error("CUDA unavailable");}
void CudaEvaluator::resident_download_best(std::vector<float>&) {throw std::runtime_error("CUDA unavailable");}
void CudaEvaluator::resident_download_population(std::vector<float>&,int) {throw std::runtime_error("CUDA unavailable");}
void CudaEvaluator::launch_evaluation(int) {throw std::runtime_error("CUDA unavailable");}

bool CudaEvaluator::runtime_available(std::string* reason) {
  if (reason) *reason = "binary built without CUDA";
  return false;
}

}  // namespace racing
