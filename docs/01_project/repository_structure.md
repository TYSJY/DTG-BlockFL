# Repository Structure

At a high level, the repository is divided into five layers:

1. **entry and configuration**
   - `run.py`
   - `configs/`
   - `manifests/`

2. **core implementation**
   - `src/fl/` for the federated training loop
   - `src/defenses/` for DTG and baseline methods
   - `src/attacks/` for poisoning and backdoor behaviors
   - `src/audit/` for append-only audit logging

3. **data and models**
   - `src/data/`
   - `src/models/`

4. **tooling**
   - `scripts/` for setup, diagnosis, batch launch, plotting, and summaries

5. **artifacts and outputs**
   - `data/` for datasets and caches
   - `outputs/` for metrics, logs, registries, figures, and TensorBoard traces

This layered organization keeps method logic, experiment definition, and execution tooling separate enough for reproducibility while still remaining manageable in a single repository.
