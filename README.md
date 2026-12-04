# Streaming Algorithms Benchmark

대용량 데이터 스트림 환경에서 Bloom Filter와 Count-Min Sketch를 직접 구현하고, 파라미터 변화에 따른 정확도, 메모리 사용량 및 처리시간을 비교·분석하는 프로젝트이다.

## 1. Dataset

- Dataset: MovieLens 1M
- Total records: 1,000,209
- Unique users: 6,040
- Unique movies: 3,706
- Unique user-movie pairs: 1,000,209
- Source: [GroupLens MovieLens 1M](https://files.grouplens.org/datasets/movielens/ml-1m.zip)

데이터는 전체 파일을 한 번에 적재하지 않고 한 줄씩 읽어 처리한다.

## 2. Algorithms

### Bloom Filter

- 사용자-영화 평점 기록의 존재 여부를 근사 판정
- SHA-256 기반 Double Hashing
- bytearray 기반 비트 배열
- False Positive Rate 및 False Negative Rate 측정
- Set 기반 Ground Truth 비교

### Count-Min Sketch

- 영화별 평점 기록의 빈도를 근사 추정
- SHA-256 기반 Double Hashing
- 고정 크기의 2차원 카운터 배열
- MAE, MRE 및 정확 일치율 측정
- Dictionary 기반 Ground Truth 비교

## 3. Experimental Environment

- Python 3.12.2
- Windows 11
- VS Code
- NumPy
- Matplotlib

## 4. Experimental Parameters

| Algorithm | Parameter | Values |
|---|---|---|
| Bloom Filter | Bit array size | 4M, 8M, 16M bits |
| Bloom Filter | Hash count | 3, 5, 7 |
| Count-Min Sketch | Width | 256, 1024, 4096 |
| Count-Min Sketch | Depth | 2, 4, 6 |

각 알고리즘별 9가지, 총 18가지 파라미터 조합을 비교한다.

## 5. Experimental Results

### Best Accuracy Configuration

| Metric | Bloom Filter | Count-Min Sketch |
|---|---:|---:|
| Parameters | m=16M, k=7 | w=4096, d=6 |
| Accuracy / Exact match rate | 99.995% | 95.20% |
| FPR / MAE | 0.01% | 1.6503 |
| Memory usage | 1.9074 MiB | 0.1881 MiB |
| Processing time | 8.5577 sec | 6.3918 sec |
| Throughput | 116,879 records/sec | 156,484 records/sec |

모든 Bloom Filter 실험에서 False Negative는 0건이었으며, 모든 Count-Min Sketch 실험에서 과소 추정은 0건이었다.

### Memory Comparison

| Data Structure | Memory Usage |
|---|---:|
| Exact Set | 136.0450 MiB |
| Bloom Filter | 1.9074 MiB |
| Exact Dictionary | 0.2718 MiB |
| Count-Min Sketch | 0.1881 MiB |

메모리 사용량은 자료구조 크기를 기준으로 측정하였으며, 처리시간은 각 파라미터 조합에서 1회 측정한 결과이다.

## 6. Installation and Execution

패키지 설치:

`pip install -r requirements.txt`

MovieLens 1M 데이터셋을 다운로드하고 압축 해제한 후 `ratings.dat` 파일을 `data/` 폴더에 배치한다.

비교 실험 실행:

`python main.py`

결과 그래프 생성:

`python plot_results.py`

## 7. Project Structure

- `data/` — 데이터셋 저장 경로
- `src/bloom_filter.py` — Bloom Filter 구현
- `src/count_min_sketch.py` — Count-Min Sketch 구현
- `main.py` — Ground Truth 및 비교 실험
- `plot_results.py` — 실험 결과 시각화
- `results/results.json` — 전체 실험 결과
- `results/bloom_filter.csv` — Bloom Filter 측정 결과
- `results/count_min_sketch.csv` — Count-Min Sketch 측정 결과
- `results/graphs/` — 실험 결과 그래프 12종
- `requirements.txt` — 실행 환경 의존성

## 8. Conclusion

Bloom Filter는 데이터 존재 여부를 판정하는 작업에서 높은 메모리 효율성을 보였다. Count-Min Sketch는 제한된 메모리 환경에서 항목별 빈도를 근사적으로 추정하는 데 유용하였다.

실험 결과, 메모리 크기의 증가는 정확도 개선에 기여했으나, 해시 함수 개수와 카운터 배열의 깊이 증가는 추가적인 연산 비용을 발생시킬 수 있었다.

따라서 실제 스트리밍 환경에서는 서비스의 목적과 허용 오차, 메모리 및 처리시간을 고려하여 적절한 알고리즘과 파라미터를 선택해야 한다.