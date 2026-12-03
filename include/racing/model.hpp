#pragma once

#include <cstddef>
#include <vector>
#include <string>

namespace racing {

struct EvalConfig {
  int controls = 32;
  int samples = 256;
  int propagation_passes = 16;
  bool adaptive = false;
  float friction = 1.25f;
  float gravity = 9.81f;
  float max_speed = 78.0f;
  float acceleration = 5.5f;
  float braking = 9.0f;
  float safety_margin = 0.35f;
  float violation_penalty = 1000.0f;
};

struct Track {
  std::vector<double> center_x;
  std::vector<double> center_y;
  std::vector<double> normal_x;
  std::vector<double> normal_y;
  std::vector<double> half_width;
  std::vector<double> width_left;
  std::vector<double> width_right;

  [[nodiscard]] std::size_t size() const { return center_x.size(); }
};

struct EvalScratch {
  std::vector<double> path_x;
  std::vector<double> path_y;
  std::vector<float> speed;
  std::vector<float> segment_length;
  int passes_used = 0;

  void resize(std::size_t n);
};

Track make_procedural_track(int samples);
Track load_track_csv(const std::string& path, int samples);
Track load_track_csv_smooth(const std::string& path, int samples, double reference_spacing = 5.0);

float evaluate_candidate_cpu(const Track& track, const float* controls,
                             const EvalConfig& config,
                             EvalScratch& scratch);

void evaluate_population_cpu(const Track& track,
                             const std::vector<float>& population,
                             int population_size,
                             const EvalConfig& config,
                             std::vector<float>& fitness);

void evaluate_population_openmp(const Track& track,
                                const std::vector<float>& population,
                                int population_size, const EvalConfig& config,
                                std::vector<float>& fitness);

}  // namespace racing
