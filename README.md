# MeVILAS

**Medical Evidence, Vision and Intelligent Learning Assessment System**

MeVILAS is a research prototype exploring a bridge between narrow medical AI and human-level medical intelligence.

It maps weak signals across blood tests, imaging such as X-ray, symptoms, family history, vitals and longitudinal change. A council of specialised AI minds votes, multi-outcome reinforcement learning scores candidate next actions, safety rules can veto unsafe actions, and explainable AI shows the evidence map and reasoning.

## Important disclaimer

This is a simulated research prototype only. It is not a medical device and must not be used for diagnosis or treatment. Doctor review is required for any real medical decision.

## Run

```bash
python3 app.py
```

Open http://127.0.0.1:8000

## Test

```bash
python3 -m unittest discover -s tests -v
```

## Architecture

Weak clues → Evidence mapping → Council voting → Causal outcome simulation → Multi-outcome RL reward → Safety veto → Elected action → XAI explanation → Doctor review

## Authors

- Goutam V Narayankar
- Anushka V Hiremath

## Research direction

- Weak-signal early disease risk mapping
- All-test diagnostic excellence: blood, X-ray, CT, MRI, ultrasound, ECG, pathology and vitals
- Human-level medical reasoning with uncertainty and empathy
- Constrained multi-objective RL for next-test and escalation decisions
- Faithful explainable AI evidence maps
- Continual learning with privacy, bias monitoring and doctor oversight
