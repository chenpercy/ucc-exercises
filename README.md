# UC Capital 2026/Q1 V1 - Solutions

本資料夾提供 3 題可執行參考解法（Python 3）。

## 檔案結構

- `exercises/q1_scheduler.py`：題目一 排班問題（含突發不可上班重排）
- `exercises/q2_tree_walk.py`：題目二 Tree Walk（高頻查詢最佳化）
- `exercises/q4_pattern_analysis.py`：題目四 圖形規律分析（演算法化量測）
- `run_all.py`：一次執行三題 demo

---

## 題目一：排班問題

### 解法

將問題建模成 Max Flow / Bipartite Matching：

- Source -> 員工節點：容量 = 每人最多班數（2）
- 員工 -> 星期節點：若該員工該日可上班，容量 = 1
- 星期節點 -> Sink：容量 = 1（每天恰好一人）

若最大流量 == 5（Mon~Fri），則存在合法班表。
突發「某員工某天臨時不能上」時，只要移除該邊後重新跑一次 Max Flow，即可得到新排班或判定無解。

### Scheduler 圖示

<img src="mermaid/scheduler-1.png" alt="Scheduler Diagram 1" width="50%" />
<img src="mermaid/scheduler-2.png" alt="B員工無法在Thu上班" width="50%" />

### 複雜度

- 單次排班：Edmonds-Karp 約 `O(VE^2)`，本題規模很小（固定 5 天）非常快。
- 重排：同級複雜度，實務上可在毫秒級完成。

---

## 題目二：Tree Walk

### 解法

一次讀入字串建立 Binary Tree，並建立 `value -> node` 索引，讓查詢可 O(1) 找到節點。
每次查詢 `start -> end`：

1. 找 Lowest Common Ancestor（走 parent 鏈）
2. `start -> LCA` 產生若干「上」
3. `LCA -> end` 反推左右路徑，輸出「左 / 右」

### 為何適合幾十萬次查詢

- 預處理一次，查詢只走樹高
- 深度上限 10，故每次查詢近似常數時間
- 記憶體只存 parent/left/right + 一份 index

---

## 題目四：分析歸納題

### 解法

以程式對圖形做可重現分析（不是主觀描述），目前輸出指標：

- 亮度均值（全局亮暗）
- 垂直對稱分數（0~1）
- 水平對稱分數（0~1）
- 邊緣密度（估計紋理/複雜度）
- 星號標記座標與其對應顏色（由 `pptx` 向量圖形解析）

這些指標可作為「趨勢、規則」的證據基礎，後續可擴充週期性分析（FFT）或分形維度。

### 結論（演算法證據）

根據 `q4_pattern_analysis.py` 的量化結果，可得到以下可驗證結論：

- **左右對稱明顯、上下次之**
`vertical_symmetry_score = 0.8751`、`horizontal_symmetry_score = 0.7854`，表示圖形更接近沿垂直中線鏡射。
- **色彩呈現離散區塊規律**
量化色盤主色比例約為：green `0.2882`、blue `0.2671`、red `0.2224`、yellow `0.2224`。四色合計幾乎覆蓋全圖，且比例接近，支持「非隨機、規則分區」。
- **紋理密度低、邊界集中**
`edge_density = 0.0324`，代表大部分區域是平滑色塊，變化集中在色塊邊界。
- **亮度存在輕微由上到下增加趨勢**
象限平均亮度為 TL `122.07`、TR `122.56`、BL `124.56`、BR `125.35`，可見下半部略亮於上半部。
- **星號標記對應關鍵色塊**
`star#1 -> green`、`star#2 -> red`，支持星號為「引導觀察重點區域」的設計，而非裝飾。

---

## Testing Results

```bash
[Q1]
Initial schedule -> {'Mon': 'A', 'Tue': 'A', 'Thu': 'B', 'Fri': 'B', 'Wed': 'C'}
B cannot work Thu -> {'Mon': 'A', 'Tue': 'A', 'Fri': 'B', 'Wed': 'C', 'Thu': 'C'}

[Q2]
B -> F: 上右右
E -> D: 上上左右

[Q4]
Pattern analysis for image1.png
 size: (575, 313)
 mean_intensity: 123.64
 vertical_symmetry_score: 0.8751
 horizontal_symmetry_score: 0.7854
 edge_density: 0.0324
 dominant_colors (rgb, ratio):
  - (112, 173, 71): 0.2882
  - (0, 112, 192): 0.2671
  - (255, 0, 0): 0.2224
  - (255, 192, 0): 0.2224
 quadrant_mean_intensity:
  - TL: 122.07
  - TR: 122.56
  - BL: 124.56
  - BR: 125.35
 transition_density:
  mean_row_transition: 0.0062
  mean_col_transition: 0.0205
  top_rows (index, density): [(0, 0.007), (1, 0.007), (2, 0.007), (3, 0.007), (4, 0.007)]
  top_cols (index, density): [(0, 0.0256), (1, 0.0256), (2, 0.0256), (3, 0.0256), (4, 0.0256)]
 star_markers:
  - star#1 at (404,156) rgb=(112, 173, 71) => green
  - star#2 at (174,228) rgb=(255, 0, 0) => red
 interpretation:
  - Stars are annotation markers highlighting selected color blocks.
  - They likely indicate 'key cells' for discussing regional patterns.
```
