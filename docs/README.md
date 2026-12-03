# 程式導讀與資料夾整理

## 程式在做什麼

程式可載入三條公開 TUM 賽道，或產生人工賽道，用基因演算法（GA）搜尋跑線。每個候選解是一串
左右偏移控制點；評估器將它插值成跑線，檢查越界，估算曲率限速與加速／煞車
後的圈時。分數越小越好；越界會加上懲罰。

`cuda-resident` 把評估、選擇、交配、突變和菁英保留都放在 GPU，族群每代
不必搬回 CPU。`cpu`、`omp` 和 `cuda` 分別是序列、完整 OpenMP、只卸載評估
的比較版本。新實驗使用 `--shared-evolution` 讓它們共用演化算子和亂數串流。
最新修正模型實驗為 `results/smooth_20261129/`；期末報告與簡報在 `paper/` 和 `slides/`。
公開賽道請加 `--smooth-track`，使用固定 5 m 尺度的 C2 幾何；不加則重現舊模型。

## 建議閱讀順序

1. `../src/main.cpp` 的 `run_ga()`：建立族群、逐代評估和演化、保存最佳解。
2. `../src/model.cpp` 的 `evaluate_candidate_cpu()`：一條跑線如何轉成圈時。
3. 同檔的 `evaluate_population_openmp()`：各 CPU 執行緒分別評估不同候選。
4. `../src/cuda_evaluator.cu` 的 `evaluate_kernel()`：一個 GPU thread 算一個候選。
5. 同檔的 `best_kernel()`、`final_best_kernel()`、`breed_kernel()`：GPU 最佳解歸約與繁殖。
6. `../include/racing/evolution.hpp`：CPU／GPU 共用的每個子代亂數與演化算子。

`include/racing/model.hpp` 定義賽道、車輛設定與暫存資料；
`include/racing/cuda_evaluator.hpp` 定義 GPU 評估介面和計時資料。
`cuda_stub.cpp` 讓純 CPU 版本在不連結 CUDA 時仍可編譯。
`src/track.cpp` 讀取左右不等寬 CSV 並建立封閉插值中心線；`src/repair.cpp`
是所有後端共用的密集取樣檢查／偏移縮回後處理。
`src/experiments.cpp` 是獨立的搬移／搜尋算子消融驅動程式，使用同一個評估器；
不是另一套主程式或第三方 GA。

## 資料夾

| 路徑 | 用途 |
|---|---|
| `src/` | 演算法與平行化實作 |
| `include/racing/` | 共用資料結構與函式介面 |
| `tests/` | 圓形解析答案、速度限制、數值一致性測試 |
| `build/` | 編譯產生的 CPU 和 CUDA 執行檔 |
| `scripts/` | 跑實驗、畫圖與按需打包 |
| `data/tracks/` | 公開賽道、來源雜湊與授權 |
| `paper/` | 文件 Git 倉庫根目錄；英文 ACM final report、圖片與 PDF |
| `slides/` | 12/17 簡報與排練提示 |
| `results/gpu_focus_20261129/` | GPU-resident、完整 GA 加速、cold/warm 與品質實驗 |
| `results/extension_20261129/` | 第一輪新增消融、解析度問題診斷、當時原始碼快照 |
| `results/smooth_20261129/` | 修正幾何後的正式方法／速度／跑線驗證 |
| `results/final_20261128/` | 前一版評估器、CPU scaling、layout、解析度與 profiler 紀錄 |
| `results/study_20261023_v2/` | 保留的修正版實驗、最佳跑線與速度資料 |
| `paper/proposal/` | 原始英文計畫書、引用、圖表、支撐 CSV 與模板 |
| `docs/` | 本導讀 |
| `.latex/` | 隱藏的 PDF 編譯工具；不屬於演算法 |

## 常用操作

在 `~/PP_Final` 執行：

```bash
make cpu cuda repair
./build/racing_ga_cuda --backend cuda-resident --smooth-track --track data/tracks/handling_track.csv --adaptive --population 8192 --samples 8192 --generations 80 --seed 42 --output-prefix results/demo/handling
```

這會輸出 `demo.controls.csv`（最佳控制點）、`demo.path.csv`（座標和速度）、
`demo.history.csv`（各代分數和計時）。`--backend cpu` 或 `omp` 可切換評估方式。

目前主要使用 `scripts/run_gpu_focus.py`、`analyze_gpu_focus.py`、
`tests/verify_gpu_focus.py` 和 `package_final.py`，負責新實驗、精簡圖表、
全部最佳解的獨立驗證與打包。`--warm-start` 排除初始化和一次不演化的預熱評估，
cold／warm 結果分開比較。GPU-resident 的 history 只下載 best，mean 欄位為 NaN。

前一版使用 `scripts/run_final_study.py`、`postprocess_final.py`、
`run_resolution_study.py`、`analyze_final.py` 和 `package_final.py`。
它們分別負責主實驗、共用密集修復、解析度敏感度、分析畫圖、最終打包。
`compare_gpus.py` 補做兩張 GPU 的獨立單卡比較。舊的 `run_study.py`、
`analyze_study.py` 和 `package_submission.py` 只供重現十月 proposal。

## 2026-10-23 清理紀錄

37 個項目已用 `gio trash` 移入資源回收筒，可恢復：舊版實驗目錄、18 份
初期診斷 CSV、三份 PDF 編譯日誌、Python 快取、兩個測試執行檔、三張
PDF 預覽、一份 BibTeX 日誌，以及八份未使用的 ACM 範例／BibLaTeX 檔案。
目前使用的 `acmart.cls`、`ACM-Reference-Format.bst` 和 README.txt 保留。

原本根目錄的三份交接文件與 PDF／ZIP 副本在搬移前已不在原位置，未列入
上述 37 個項目，也沒有搬入本目錄。此處只記錄可確認的清理結果。

核心原始碼、有效實驗、作者資料、Git 歷史與 PDF 工具皆保留。
範例檔刪除和文件修改尚未 commit/push；資源回收筒也沒有清空。
