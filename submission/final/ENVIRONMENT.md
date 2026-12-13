# Reproduction environment

The expanded evaluation ran on Windows with Python 3.12.10, PyTorch 2.14.1+cu130, TorchVision 0.29.1+cu130 and an NVIDIA Quadro T1000 with 4,096 MiB and driver 610.60. It used float32 on CUDA. Each timed continuation synchronizes the device. The reported memory is peak allocated CUDA memory starting with the shared pilot and other case tensors resident. Method wall times are descriptive and can vary with host load.

Supporting packages observed in the run include NumPy 2.5.5, Pillow 13.0.0, SciPy 1.18.1, scikit-image 0.26.0, Matplotlib 3.11.2, huggingface-hub 2.7.0, tqdm 4.70.1, timm 1.0.32, einops 0.8.2 and PyWavelets 1.10.0. Input preparation used default OpenCV 5.1.0 PNG encoding with exact hash verification. The original Octave comparison used Octave 10.3.0 and Image 2.18.1 on CPU. The environment files are included for reference alongside the measured versions.

The DRUNet model comes from repository `deepinv/drunet`, revision `7e079a6800958ae777b48e41fc1202a2ee21ecbe`, file `drunet_color.pth`, SHA-256 `479abe3c5327dfd10ff54a80ec7d4098ca80752a5c9492cdff31cee430bec4b4`. Install the model in the Hugging Face cache before setting offline mode. [Checkpoint source](https://huggingface.co/deepinv/drunet/tree/7e079a6800958ae777b48e41fc1202a2ee21ecbe)

The repository has an unborn `master` branch. Source files and inputs are identified by SHA-256 in the frozen protocol and release file manifest. The workspace also contains a byte-verified original snapshot. [Freeze](../../phase4_final/expanded_freeze.json) · [Preservation inventory](../../phase1_evidence/manifest.csv)
