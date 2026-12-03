#include "racing/cuda_evaluator.hpp"
#include "racing/model.hpp"
#include "racing/evolution.hpp"

#include <algorithm>
#include <chrono>
#include <cmath>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <memory>
#include <limits>
#include <numeric>
#include <random>
#include <stdexcept>
#include <string>
#include <vector>

namespace {

using Clock = std::chrono::steady_clock;

struct Options {
  std::string backend = "cpu";
  int population = 2048;
  int generations = 80;
  int controls = 32;
  int samples = 256;
  int seed = 42;
  int repetitions = 9;
  int passes = 16;
  double time_budget = 0.0;
  std::string track;
  bool random_search = false;
  bool adaptive = false;
  bool smooth_track = false;
  double reference_spacing = 5.0;
  bool shared_evolution = false;
  bool warm_start = false;
  bool self_test = false;
  bool benchmark = false;
  std::string output_prefix;
  std::string validate_controls;
};

struct HistoryRow {
  int generation;
  float best;
  float mean;
  double evaluation_ms;
  racing::CudaTiming cuda;
  double elapsed_ms;
};

void print_usage(const char* program) {
  std::cout
      << "Usage: " << program << " [options]\n"
      << "  --backend cpu|omp|cuda|cuda-soa  evaluator (cuda: candidate-major)\n"
      << "  --backend cuda-resident   GPU fitness, selection and breeding\n"
      << "  --shared-evolution        common CPU/GPU deterministic random streams\n"
      << "  --warm-start              exclude setup and one warmup evaluation for all backends\n"
      << "  --track PATH             TUM CSV; default is procedural track\n"
      << "  --smooth-track           C2 periodic track/offset-scale interpolation\n"
      << "  --reference-spacing M    physical reference knots (default: 5 m; 0: raw C2)\n"
      << "  --passes N               paired speed sweeps (default: 16)\n"
      << "  --time-budget SECONDS    stop after completed generations\n"
      << "  --random-search          fresh populations instead of GA evolution\n"
      << "  --adaptive               stop speed sweeps once no value changes\n"
      << "  --validate-controls PATH re-score saved controls and check constraints\n"
      << "  --population N           GA population size (default: 2048)\n"
      << "  --generations N          number of generations (default: 80)\n"
      << "  --controls N             lateral-offset controls (default: 32)\n"
      << "  --samples N              dense path samples (default: 256)\n"
      << "  --seed N                 random seed (default: 42)\n"
      << "  --output-prefix PATH     write .history/.path/.controls CSVs\n"
      << "  --benchmark              benchmark evaluation only\n"
      << "  --repetitions N          benchmark repetitions (default: 9)\n"
      << "  --self-test              run correctness checks\n";
}

int parse_int(const std::string& value, const char* name) {
  std::size_t used = 0;
  const int result = std::stoi(value, &used);
  if (used != value.size()) throw std::invalid_argument(std::string("invalid ") + name);
  return result;
}

Options parse_options(int argc, char** argv) {
  Options options;
  for (int i = 1; i < argc; ++i) {
    const std::string argument = argv[i];
    auto value = [&]() -> std::string {
      if (i + 1 >= argc) throw std::invalid_argument("missing value after " + argument);
      return argv[++i];
    };
    if (argument == "--backend") options.backend = value();
    else if (argument == "--track") options.track = value();
    else if (argument == "--passes") options.passes = parse_int(value(), "passes");
    else if (argument == "--time-budget") options.time_budget = std::stod(value());
    else if (argument == "--random-search") options.random_search = true;
    else if (argument == "--adaptive") options.adaptive = true;
    else if (argument == "--smooth-track") options.smooth_track = true;
    else if (argument == "--reference-spacing") options.reference_spacing = std::stod(value());
    else if (argument == "--shared-evolution") options.shared_evolution = true;
    else if (argument == "--warm-start") options.warm_start = true;
    else if (argument == "--population") options.population = parse_int(value(), "population");
    else if (argument == "--generations") options.generations = parse_int(value(), "generations");
    else if (argument == "--controls") options.controls = parse_int(value(), "controls");
    else if (argument == "--samples") options.samples = parse_int(value(), "samples");
    else if (argument == "--seed") options.seed = parse_int(value(), "seed");
    else if (argument == "--repetitions") options.repetitions = parse_int(value(), "repetitions");
    else if (argument == "--output-prefix") options.output_prefix = value();
    else if (argument == "--validate-controls") options.validate_controls = value();
    else if (argument == "--self-test") options.self_test = true;
    else if (argument == "--benchmark") options.benchmark = true;
    else if (argument == "--help" || argument == "-h") {
      print_usage(argv[0]);
      std::exit(0);
    } else {
      throw std::invalid_argument("unknown option: " + argument);
    }
  }
  if (options.backend != "cpu" && options.backend != "omp" && options.backend != "cuda" && options.backend != "cuda-soa" && options.backend != "cuda-resident") {
    throw std::invalid_argument("unknown backend");
  }
  if(options.backend=="cuda-resident") {
    options.shared_evolution=true;
    if(options.random_search || options.benchmark) throw std::invalid_argument("resident backend is a GA mode");
  }
  if(options.shared_evolution && options.random_search)
    throw std::invalid_argument("shared-evolution GA cannot be combined with random-search");
  if (options.population < 2 || options.generations < 0 || options.controls < 4 ||
      options.samples < 16 || options.repetitions < 1 || options.passes < 1 ||
      options.population > 1000000 || options.samples > 65536 || options.controls > 256 ||
      !std::isfinite(options.time_budget) || options.time_budget < 0 ||
      !std::isfinite(options.reference_spacing) || options.reference_spacing<0 || options.reference_spacing>100) {
    throw std::invalid_argument("numeric options are outside the supported range");
  }
  return options;
}

racing::Track make_track(const Options& options) {
  return options.track.empty() ? racing::make_procedural_track(options.samples) :
      (options.smooth_track?racing::load_track_csv_smooth(options.track,options.samples,options.reference_spacing):
                            racing::load_track_csv(options.track, options.samples));
}

std::vector<float> random_population(int population_size, int controls,
                                     std::mt19937& generator) {
  std::uniform_real_distribution<float> distribution(-0.7f, 0.7f);
  std::vector<float> population(
      static_cast<std::size_t>(population_size) * controls);
  for (float& value : population) value = distribution(generator);
  std::fill(population.begin(), population.begin() + controls, 0.0f);
  return population;
}

int run_self_test(const Options& options) {
  racing::EvalConfig config;
  config.controls = options.controls;
  config.samples = options.samples; config.propagation_passes = options.passes; config.adaptive = options.adaptive;
  const racing::Track track = make_track(options);
  racing::EvalScratch scratch;
  std::vector<float> centered(config.controls, 0.0f);
  const float center_fitness = racing::evaluate_candidate_cpu(
      track, centered.data(), config, scratch);
  if (!std::isfinite(center_fitness) || center_fitness <= 0.0f) {
    throw std::runtime_error("centerline evaluation is not finite and positive");
  }

  std::vector<float> invalid(config.controls, 1.2f);
  const float invalid_fitness = racing::evaluate_candidate_cpu(
      track, invalid.data(), config, scratch);
  if (!(invalid_fitness > center_fitness + 100.0f)) {
    throw std::runtime_error("boundary violation was not penalized");
  }

  std::mt19937 generator(12345);
  constexpr int test_population_size = 31;
  std::vector<float> population = random_population(
      test_population_size, config.controls, generator);
  std::vector<float> cpu_fitness;
  racing::evaluate_population_cpu(track, population, test_population_size,
                                  config, cpu_fitness);
  std::vector<float> omp_fitness;
  racing::evaluate_population_openmp(track,population,test_population_size,config,omp_fitness);
  if (cpu_fitness!=omp_fitness) throw std::runtime_error("OpenMP mismatch");
  int min_sweeps=1000000,max_sweeps=0;
  for (int i = 0; i < test_population_size; ++i) {
    const float individual = racing::evaluate_candidate_cpu(
        track, population.data() + static_cast<std::size_t>(i) * config.controls,
        config, scratch);
    if (std::abs(individual - cpu_fitness[i]) > 1e-5f) {
      throw std::runtime_error("CPU batch/individual mismatch");
    }
    min_sweeps=std::min(min_sweeps,scratch.passes_used);
    max_sweeps=std::max(max_sweeps,scratch.passes_used);
  }

  if (options.backend == "cuda" || options.backend == "cuda-soa" || options.backend=="cuda-resident") {
    racing::CudaEvaluator evaluator(track, config, test_population_size, options.backend == "cuda-soa");
    std::vector<float> gpu_fitness;
    evaluator.evaluate(population, test_population_size, gpu_fitness);
    float maximum_relative_error = 0.0f;
    for (int i = 0; i < test_population_size; ++i) {
      const float difference = std::abs(cpu_fitness[i] - gpu_fitness[i]);
      const float relative = difference / std::max(std::abs(cpu_fitness[i]), 1.0f);
      maximum_relative_error = std::max(maximum_relative_error, relative);
      if (relative > 5e-4f && difference > 2e-3f) {
        throw std::runtime_error("CPU/CUDA fitness mismatch at candidate " +
                                 std::to_string(i));
      }
    }
    std::cout << "CUDA comparison max_relative_error=" << maximum_relative_error
              << '\n';
    if(options.backend=="cuda-resident") {
      evaluator.begin_resident(population,test_population_size);
      float best=evaluator.resident_evaluate(test_population_size);
      int best_index=std::min_element(gpu_fitness.begin(),gpu_fitness.end())-gpu_fitness.begin();
      if(best!=gpu_fitness[best_index])throw std::runtime_error("resident best reduction mismatch");
      std::vector<float> expected(population.size()),actual;
      for(int c=0;c<test_population_size;++c)racing::breed_child(population.data(),gpu_fitness.data(),
          expected.data(),test_population_size,config.controls,c,best_index,7,1337);
      evaluator.resident_evolve(test_population_size,7,1337);
      evaluator.resident_download_population(actual,test_population_size);
      float error=0;for(std::size_t i=0;i<actual.size();++i)error=std::max(error,std::abs(actual[i]-expected[i]));
      if(error>2e-6f)throw std::runtime_error("resident breeding mismatch");
      std::cout<<"RESIDENT_BREED_PASS max_abs_error="<<error<<'\n';
    }
  }
  std::cout << "SELF_TEST_PASS backend=" << options.backend
            << " centerline_fitness=" << center_fitness
            << " invalid_fitness=" << invalid_fitness << '\n';
  std::cout << "SWEEPS min=" << min_sweeps << " max=" << max_sweeps << '\n';
  return 0;
}

double median(std::vector<double> values) {
  std::sort(values.begin(), values.end());
  const std::size_t middle = values.size() / 2;
  if (values.size() % 2 == 1) return values[middle];
  return 0.5 * (values[middle - 1] + values[middle]);
}

int run_benchmark(const Options& options) {
  racing::EvalConfig config;
  config.controls = options.controls;
  config.samples = options.samples; config.propagation_passes = options.passes; config.adaptive = options.adaptive;
  const racing::Track track = make_track(options);
  std::mt19937 generator(options.seed);
  const std::vector<float> population = random_population(
      options.population, config.controls, generator);
  std::vector<float> fitness;
  std::unique_ptr<racing::CudaEvaluator> cuda;
  if (options.backend == "cuda" || options.backend == "cuda-soa") {
    cuda = std::make_unique<racing::CudaEvaluator>(track, config,
                                                   options.population, options.backend == "cuda-soa");
  }

  auto evaluate = [&]() {
    if (cuda) cuda->evaluate(population, options.population, fitness);
    else if (options.backend == "omp") racing::evaluate_population_openmp(
        track, population, options.population, config, fitness);
    else racing::evaluate_population_cpu(track, population, options.population,
                                         config, fitness);
  };
  evaluate();
  std::vector<double> elapsed;
  std::ofstream raw;
  if (!options.output_prefix.empty()) {
    auto parent=std::filesystem::path(options.output_prefix).parent_path();
    if (!parent.empty()) std::filesystem::create_directories(parent);
    raw.open(options.output_prefix+".timings.csv");
    raw << "repetition,total_ms,h2d_ms,kernel_ms,d2h_ms\n";
  }
  double h2d = 0.0, kernel = 0.0, d2h = 0.0;
  for (int repetition = 0; repetition < options.repetitions; ++repetition) {
    const auto begin = Clock::now();
    evaluate();
    const auto end = Clock::now();
    elapsed.push_back(std::chrono::duration<double, std::milli>(end - begin).count());
    const auto stage=cuda ? cuda->last_timing() : racing::CudaTiming{};
    if (raw) raw << repetition << ',' << std::setprecision(10) << elapsed.back() << ','
                 << stage.host_to_device_ms << ',' << stage.kernel_ms << ','
                 << stage.device_to_host_ms << '\n';
    if (cuda) {
      const racing::CudaTiming timing = cuda->last_timing();
      h2d += timing.host_to_device_ms;
      kernel += timing.kernel_ms;
      d2h += timing.device_to_host_ms;
    }
  }
  std::cout << std::fixed << std::setprecision(4)
            << "BENCHMARK backend=" << options.backend
            << " population=" << options.population
            << " controls=" << options.controls
            << " samples=" << options.samples
            << " repetitions=" << options.repetitions
            << " median_total_ms=" << median(elapsed);
  if (cuda) {
    std::cout << " mean_h2d_ms=" << h2d / options.repetitions
              << " mean_kernel_ms=" << kernel / options.repetitions
              << " mean_d2h_ms=" << d2h / options.repetitions;
  }
  std::cout << " checksum="
            << std::accumulate(fitness.begin(), fitness.end(), 0.0) << '\n';
  return 0;
}

int tournament_select(const std::vector<float>& fitness, std::mt19937& generator) {
  std::uniform_int_distribution<int> pick(0, static_cast<int>(fitness.size()) - 1);
  int best = pick(generator);
  for (int round = 1; round < 4; ++round) {
    const int candidate = pick(generator);
    if (fitness[candidate] < fitness[best]) best = candidate;
  }
  return best;
}

void save_results(const std::string& prefix, const racing::Track& track,
                  const racing::EvalConfig& config,
                  const std::vector<float>& best_controls,
                  const std::vector<HistoryRow>& history) {
  const std::filesystem::path prefix_path(prefix);
  if (!prefix_path.parent_path().empty()) {
    std::filesystem::create_directories(prefix_path.parent_path());
  }

  std::ofstream history_file(prefix + ".history.csv");
  history_file << "generation,best_fitness,mean_fitness,evaluation_ms,h2d_ms,kernel_ms,d2h_ms,elapsed_ms\n";
  history_file << std::setprecision(10);
  for (const HistoryRow& row : history) {
    history_file << row.generation << ',' << row.best << ',' << row.mean << ','
                 << row.evaluation_ms << ',' << row.cuda.host_to_device_ms << ','
                 << row.cuda.kernel_ms << ',' << row.cuda.device_to_host_ms << ',' << row.elapsed_ms << '\n';
  }

  std::ofstream controls_file(prefix + ".controls.csv");
  controls_file << "control,normalized_offset\n";
  controls_file << std::setprecision(10);
  for (int i = 0; i < config.controls; ++i) {
    controls_file << i << ',' << best_controls[i] << '\n';
  }

  racing::EvalScratch scratch;
  racing::evaluate_candidate_cpu(track, best_controls.data(), config, scratch);
  std::ofstream path_file(prefix + ".path.csv");
  path_file << "sample,center_x,center_y,left_x,left_y,right_x,right_y,path_x,path_y,speed\n";
  path_file << std::setprecision(10);
  for (int i = 0; i < config.samples; ++i) {
    path_file << i << ',' << track.center_x[i] << ',' << track.center_y[i] << ','
              << track.center_x[i] + track.width_left[i] * track.normal_x[i] << ','
              << track.center_y[i] + track.width_left[i] * track.normal_y[i] << ','
              << track.center_x[i] - track.width_right[i] * track.normal_x[i] << ','
              << track.center_y[i] - track.width_right[i] * track.normal_y[i] << ','
              << scratch.path_x[i] << ',' << scratch.path_y[i] << ','
              << scratch.speed[i] << '\n';
  }
}

int run_ga(const Options& options) {
  const auto cold_start = Clock::now();
  auto ga_start = cold_start;
  racing::EvalConfig config;
  config.controls = options.controls;
  config.samples = options.samples; config.propagation_passes = options.passes; config.adaptive = options.adaptive;
  const racing::Track track = make_track(options);
  std::mt19937 generator(options.seed);
  std::vector<float> population = random_population(
      options.population, config.controls, generator);
  std::vector<float> next(population.size());
  std::vector<float> fitness;
  std::unique_ptr<racing::CudaEvaluator> cuda;
  const bool resident=options.backend=="cuda-resident";
  if (options.backend == "cuda" || options.backend == "cuda-soa" || resident) {
    cuda = std::make_unique<racing::CudaEvaluator>(track, config,
                                                   options.population, options.backend == "cuda-soa");
  }
  if(resident)cuda->begin_resident(population,options.population);
  auto host_evaluate=[&]() {
    if(cuda)cuda->evaluate(population,options.population,fitness);
    else if(options.backend=="omp")racing::evaluate_population_openmp(track,population,options.population,config,fitness);
    else racing::evaluate_population_cpu(track,population,options.population,config,fitness);
  };
  if(options.warm_start) {
    if(resident)cuda->resident_evaluate(options.population);else host_evaluate();
    ga_start=Clock::now();
  }
  const double setup_ms=std::chrono::duration<double,std::milli>(Clock::now()-cold_start).count();

  std::vector<HistoryRow> history;
  std::vector<float> global_best(config.controls);
  float global_best_fitness = std::numeric_limits<float>::infinity();
  std::uniform_real_distribution<float> blend(-0.2f, 1.2f);
  std::uniform_real_distribution<float> chance(0.0f, 1.0f);
  std::normal_distribution<float> mutation(0.0f, 0.12f);
  const float mutation_probability = 2.0f / config.controls;

  for (int generation = 0; generation <= options.generations; ++generation) {
    const auto begin = Clock::now();
    float resident_best=0;
    if(resident)resident_best=cuda->resident_evaluate(options.population);
    else host_evaluate();
    const auto end = Clock::now();
    const double evaluation_ms =
        std::chrono::duration<double, std::milli>(end - begin).count();
    const int best_index=resident?0:int(std::min_element(fitness.begin(),fitness.end())-fitness.begin());
    const float best_value=resident?resident_best:fitness[best_index];
    const float mean=resident?std::numeric_limits<float>::quiet_NaN():
        std::accumulate(fitness.begin(),fitness.end(),0.0f)/options.population;
    if (best_value < global_best_fitness) {
      global_best_fitness = best_value;
      if(!resident)
      std::copy_n(population.begin() +
                      static_cast<std::size_t>(best_index) * config.controls,
                  config.controls, global_best.begin());
    }
    double elapsed_ms=std::chrono::duration<double,std::milli>(Clock::now()-ga_start).count();
    history.push_back({generation, global_best_fitness, mean, evaluation_ms,
                       cuda ? cuda->last_timing() : racing::CudaTiming{},elapsed_ms});
    if (generation == options.generations ||
        (options.time_budget>0 && elapsed_ms>=options.time_budget*1000)) {
      if(resident)cuda->resident_download_best(global_best);
      break;
    }
    if(resident) {cuda->resident_evolve(options.population,generation,options.seed);continue;}

    if(options.shared_evolution) {
      #pragma omp parallel for if(options.backend=="omp") schedule(static)
      for(int child=0;child<options.population;++child)
        racing::breed_child(population.data(),fitness.data(),next.data(),options.population,
            config.controls,child,best_index,generation,options.seed);
      population.swap(next);
      continue;
    }

    if (options.random_search) {
      next=random_population(options.population,config.controls,generator);
      std::copy(global_best.begin(),global_best.end(),next.begin());
      population.swap(next);
      continue;
    }

    std::copy(global_best.begin(), global_best.end(), next.begin());
    for (int child = 1; child < options.population; ++child) {
      const int first = tournament_select(fitness, generator);
      const int second = tournament_select(fitness, generator);
      for (int gene = 0; gene < config.controls; ++gene) {
        const float alpha = blend(generator);
        float value = alpha * population[static_cast<std::size_t>(first) *
                                         config.controls + gene] +
                      (1.0f - alpha) *
                          population[static_cast<std::size_t>(second) *
                                     config.controls + gene];
        if (chance(generator) < mutation_probability) value += mutation(generator);
        next[static_cast<std::size_t>(child) * config.controls + gene] =
            std::clamp(value, -0.98f, 0.98f);
      }
    }
    population.swap(next);
  }

  std::string prefix = options.output_prefix;
  if (prefix.empty()) prefix = "results/run_seed" + std::to_string(options.seed);
  const double ga_wall_ms = std::chrono::duration<double, std::milli>(
      Clock::now() - ga_start).count();
  const double cold_total_ms=std::chrono::duration<double,std::milli>(Clock::now()-cold_start).count();
  save_results(prefix, track, config, global_best, history);
  const double total_evaluation_ms = std::accumulate(
      history.begin(), history.end(), 0.0,
      [](double sum, const HistoryRow& row) { return sum + row.evaluation_ms; });
  std::cout << std::fixed << std::setprecision(5)
            << "RESULT backend=" << options.backend
            << " best_fitness=" << global_best_fitness
            << " generations=" << history.back().generation
            << " population=" << options.population
            << " total_evaluation_ms=" << total_evaluation_ms
            << " ga_wall_ms=" << ga_wall_ms
            << " cold_wall_ms=" << cold_total_ms
            << " setup_ms=" << setup_ms
            << " warm=" << int(options.warm_start)
            << " shared_evolution=" << int(options.shared_evolution)
            << " evaluated=" << history.size()*options.population
            << " output_prefix=" << prefix << '\n';
  return 0;
}

int validate_controls(const Options& options) {
  racing::EvalConfig config;
  config.controls = options.controls;
  config.samples = options.samples; config.propagation_passes = options.passes; config.adaptive = options.adaptive;
  std::ifstream input;
  if (options.validate_controls!="centerline") input.open(options.validate_controls);
  if (options.validate_controls!="centerline" && !input) throw std::runtime_error("cannot read controls file");
  std::string line;
  std::vector<float> controls;
  std::getline(input, line);
  while (std::getline(input, line)) {
    const auto comma = line.find(',');
    if (comma == std::string::npos) throw std::runtime_error("invalid controls CSV");
    controls.push_back(std::stof(line.substr(comma + 1)));
  }
  if (options.validate_controls=="centerline") controls.assign(config.controls,0);
  if (controls.size() != static_cast<std::size_t>(config.controls))
    throw std::runtime_error("controls count mismatch");
  auto track = make_track(options);
  racing::EvalScratch scratch;
  float score = racing::evaluate_candidate_cpu(track, controls.data(), config, scratch);
  double max_excess = 0.0;
  float max_acceleration_excess = 0.0f;
  float max_braking_excess = 0.0f;
  double lap = 0.0;
  for (int i = 0; i < config.samples; ++i) {
    int j = (i + 1) % config.samples;
    double offset = (scratch.path_x[i]-track.center_x[i])*track.normal_x[i]+
                    (scratch.path_y[i]-track.center_y[i])*track.normal_y[i];
    max_excess = std::max({max_excess, offset-track.width_left[i]+config.safety_margin,
                          -offset-track.width_right[i]+config.safety_margin});
    float dv2 = scratch.speed[j]*scratch.speed[j] - scratch.speed[i]*scratch.speed[i];
    max_acceleration_excess = std::max(max_acceleration_excess,
        dv2 - 2*config.acceleration*scratch.segment_length[i]);
    max_braking_excess = std::max(max_braking_excess,
        -dv2 - 2*config.braking*scratch.segment_length[i]);
    lap += 2*scratch.segment_length[i]/(scratch.speed[i]+scratch.speed[j]);
  }
  if (!options.output_prefix.empty()) save_results(options.output_prefix,track,config,controls,{});
  std::cout << std::setprecision(10) << "VALIDATION samples=" << config.samples << " fitness=" << score
            << " lap_seconds=" << lap << " boundary_excess_m=" << max_excess
            << " accel_excess_v2=" << max_acceleration_excess
            << " brake_excess_v2=" << max_braking_excess << '\n';
  if (!std::isfinite(score) || max_excess > 1e-4f ||
      max_acceleration_excess > 0.005f || max_braking_excess > 0.005f) return 1;
  return 0;
}

}  // namespace

int main(int argc, char** argv) {
  try {
    const Options options = parse_options(argc, argv);
    if (!options.validate_controls.empty()) return validate_controls(options);
    if (options.self_test) return run_self_test(options);
    if (options.benchmark) return run_benchmark(options);
    return run_ga(options);
  } catch (const std::exception& error) {
    std::cerr << "error: " << error.what() << '\n';
    return 1;
  }
}
