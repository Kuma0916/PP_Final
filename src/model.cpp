#include "racing/model.hpp"

#include <algorithm>
#include <cmath>
#include <stdexcept>

namespace racing {
namespace {

constexpr double kPi = 3.14159265358979323846;

double catmull_rom(double p0, double p1, double p2, double p3, double t) {
  const double t2 = t * t;
  const double t3 = t2 * t;
  return 0.5f * ((2.0f * p1) + (-p0 + p2) * t +
                 (2.0f * p0 - 5.0f * p1 + 4.0f * p2 - p3) * t2 +
                 (-p0 + 3.0f * p1 - 3.0f * p2 + p3) * t3);
}

int wrap_index(int i, int n) {
  i %= n;
  return i < 0 ? i + n : i;
}

double interpolated_offset(const float* controls, int control_count,
                          int sample, int sample_count) {
  const double u = static_cast<double>(sample) * control_count / sample_count;
  const int base = static_cast<int>(std::floor(u));
  const double t = u - base;
  return catmull_rom(controls[wrap_index(base - 1, control_count)],
                     controls[wrap_index(base, control_count)],
                     controls[wrap_index(base + 1, control_count)],
                     controls[wrap_index(base + 2, control_count)], t);
}

}  // namespace

void EvalScratch::resize(std::size_t n) {
  path_x.resize(n);
  path_y.resize(n);
  speed.resize(n);
  segment_length.resize(n);
}

Track make_procedural_track(int samples) {
  if (samples < 16) {
    throw std::invalid_argument("track requires at least 16 samples");
  }

  Track track;
  track.center_x.resize(samples);
  track.center_y.resize(samples);
  track.normal_x.resize(samples);
  track.normal_y.resize(samples);
  track.half_width.resize(samples);
  track.width_left.resize(samples);
  track.width_right.resize(samples);

  for (int i = 0; i < samples; ++i) {
    const double theta = 2.0f * kPi * i / samples;
    const double radius = 82.0f + 13.0f * std::cos(3.0f * theta) +
                         6.0f * std::sin(2.0f * theta);
    track.center_x[i] = radius * std::cos(theta);
    track.center_y[i] = 0.72f * radius * std::sin(theta);
    track.half_width[i] = 6.5f + 0.8f * std::sin(theta + 0.4f);
    track.width_left[i] = track.width_right[i] = track.half_width[i];
  }

  for (int i = 0; i < samples; ++i) {
    const int prev = wrap_index(i - 1, samples);
    const int next = wrap_index(i + 1, samples);
    const double tx = track.center_x[next] - track.center_x[prev];
    const double ty = track.center_y[next] - track.center_y[prev];
    const double inv_norm = 1.0f / std::max(std::sqrt(tx * tx + ty * ty), 1e-8);
    track.normal_x[i] = -ty * inv_norm;
    track.normal_y[i] = tx * inv_norm;
  }
  return track;
}

float evaluate_candidate_cpu(const Track& track, const float* controls,
                             const EvalConfig& config,
                             EvalScratch& scratch) {
  const int n = config.samples;
  if (config.controls < 4 || n < 16 || track.size() != static_cast<std::size_t>(n)) {
    throw std::invalid_argument("inconsistent track/evaluator dimensions");
  }
  scratch.resize(n);

  float penalty = 0.0f;
  for (int i = 0; i < n; ++i) {
    const double normalized = interpolated_offset(controls, config.controls, i, n);
    const double offset = normalized * track.half_width[i];
    const double excess = std::max({offset - track.width_left[i] + config.safety_margin,
                                    -offset - track.width_right[i] + config.safety_margin, 0.0});
    penalty += config.violation_penalty * excess * excess;
    scratch.path_x[i] = track.center_x[i] + offset * track.normal_x[i];
    scratch.path_y[i] = track.center_y[i] + offset * track.normal_y[i];
  }

  for (int i = 0; i < n; ++i) {
    const int next = (i + 1) % n;
    const double dx = scratch.path_x[next] - scratch.path_x[i];
    const double dy = scratch.path_y[next] - scratch.path_y[i];
    scratch.segment_length[i] = std::sqrt(dx * dx + dy * dy);
    if (scratch.segment_length[i] < 1e-3f) {
      penalty += config.violation_penalty;
    }
  }

  for (int i = 0; i < n; ++i) {
    const int prev = wrap_index(i - 1, n);
    const int next = (i + 1) % n;
    const double ax = scratch.path_x[i] - scratch.path_x[prev];
    const double ay = scratch.path_y[i] - scratch.path_y[prev];
    const double bx = scratch.path_x[next] - scratch.path_x[i];
    const double by = scratch.path_y[next] - scratch.path_y[i];
    const double chord_x = scratch.path_x[next] - scratch.path_x[prev];
    const double chord_y = scratch.path_y[next] - scratch.path_y[prev];
    const double a = std::sqrt(ax * ax + ay * ay);
    const double b = std::sqrt(bx * bx + by * by);
    const double c = std::sqrt(chord_x * chord_x + chord_y * chord_y);
    const double curvature = 2.0f * std::abs(ax * by - ay * bx) /
                            std::max(a * b * c, 1e-8);
    const float lateral_limit = std::sqrt(config.friction * config.gravity /
                                           std::max(curvature, 1e-6));
    scratch.speed[i] = std::min(config.max_speed, lateral_limit);
  }

  scratch.passes_used = 0;
  for (int pass = 0; pass < config.propagation_passes; ++pass) {
    bool changed=false;
    for (int i = 0; i < n; ++i) {
      const int next = (i + 1) % n;
      const float reachable = std::sqrt(scratch.speed[i] * scratch.speed[i] +
                                        2.0f * config.acceleration *
                                            scratch.segment_length[i]);
      float updated=std::min(scratch.speed[next], reachable);
      changed |= updated < scratch.speed[next];
      scratch.speed[next] = updated;
    }
    for (int i = n - 1; i >= 0; --i) {
      const int next = (i + 1) % n;
      const float brakeable = std::sqrt(scratch.speed[next] * scratch.speed[next] +
                                        2.0f * config.braking *
                                            scratch.segment_length[i]);
      float updated=std::min(scratch.speed[i], brakeable);
      changed |= updated < scratch.speed[i];
      scratch.speed[i] = updated;
    }
    ++scratch.passes_used;
    if (config.adaptive && !changed) break;
  }

  float lap_time = 0.0f;
  for (int i = 0; i < n; ++i) {
    const int next = (i + 1) % n;
    lap_time += 2.0f * scratch.segment_length[i] /
                std::max(scratch.speed[i] + scratch.speed[next], 1e-5f);
  }
  return lap_time + penalty;
}

void evaluate_population_cpu(const Track& track,
                             const std::vector<float>& population,
                             int population_size,
                             const EvalConfig& config,
                             std::vector<float>& fitness) {
  if (population_size < 1 ||
      population.size() != static_cast<std::size_t>(population_size * config.controls)) {
    throw std::invalid_argument("invalid population dimensions");
  }
  fitness.resize(population_size);
  EvalScratch scratch;
  for (int i = 0; i < population_size; ++i) {
    fitness[i] = evaluate_candidate_cpu(
        track, population.data() + static_cast<std::size_t>(i) * config.controls,
        config, scratch);
  }
}

void evaluate_population_openmp(const Track& track,
                                const std::vector<float>& population,
                                int population_size, const EvalConfig& config,
                                std::vector<float>& fitness) {
  if (population_size < 1 || population.size() !=
      static_cast<std::size_t>(population_size) * config.controls) {
    throw std::invalid_argument("invalid population dimensions");
  }
  fitness.resize(population_size);
  #pragma omp parallel
  {
    EvalScratch scratch;
    scratch.resize(config.samples);
    #pragma omp for schedule(static)
    for (int i = 0; i < population_size; ++i) {
      fitness[i] = evaluate_candidate_cpu(track, population.data() +
          static_cast<std::size_t>(i) * config.controls, config, scratch);
    }
  }
}

}  // namespace racing
