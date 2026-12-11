---
type: llm
weight: 1
---

Pass when the answer gives the Persian translation directly, keeps "three feet" («سه فوت») and adds a sensible
metric value in parentheses (about 90 centimetres, or about one metre). Fail if it only asks the user which units
to use, drops the measurement, or converts it wrongly.
