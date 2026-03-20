# Windows Workflow

The repository includes dedicated Windows launcher scripts to lower friction for first-time users. A practical order is:

1. create CPU environment
2. run doctor
3. validate project structure
4. run smoke test
5. run quick MNIST
6. run baseline trends
7. run attack trends
8. move to GPU and CIFAR workflows only after CPU-first validation succeeds

The GPU path is intentionally separated so users can first verify repository health without mixing execution and driver/toolchain debugging.
