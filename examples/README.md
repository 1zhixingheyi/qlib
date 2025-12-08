# Examples

## Requirements

Here is the minimal hardware requirements to run the `workflow_by_code` example.

- Memory: 16G
- Free Disk: 5G

## NOTE

The results will slightly vary on different OSs (the variance of annualized return will be less than 2%).
The evaluation results in the `README.md` page are from Linux OS.

## Available Examples

This directory contains various examples and benchmarks for qlib:

### Benchmarks

- **benchmarks/**: Model benchmarks including LSTM, GRU, LightGBM, CatBoost, etc.
- Each benchmark includes workflow configuration files and README with instructions

### QMT Integration (NEW)

- **qmt/**: QMT (迅投MiniQMT) integration for real-time trading and high-frequency data
- Features:
  - Real-time market data (tick-level support)
  - Live trading execution
  - Strategy integration with qlib framework
- See `qmt/README.md` for detailed usage instructions

## Usage

### Running Benchmarks

```bash
cd examples/benchmarks/LightGBM
qrun workflow_config_lightgbm_Alpha158.yaml
```

### Using QMT Integration

```bash
cd examples/qmt
python simple_strategy.py
```
