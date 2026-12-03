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

bool CudaEvaluator::runtime_available(std::string* reason) {
  if (reason) *reason = "binary built without CUDA";
  return false;
}

}  // namespace racing
