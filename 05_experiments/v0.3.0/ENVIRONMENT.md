# Experimental Computing Environment



## Hardware



- Processor: Intel Core i5-9600

- RAM: approximately 16 GB

- GPU: NVIDIA GeForce GTX 1050

- GPU memory: 2 GB

- Operating system: Windows 11



## Validated Software Environment



| Component | Version |

|---|---|

| Python | 3.11.7 |

| PyTorch | 2.7.1+cu118 |

| Torchvision | 0.22.1+cu118 |

| NumPy | 2.4.6 |

| Pandas | 3.1.2 |

| OpenCV | 5.1.0 |

| Ultralytics | 8.3.200 |

| CUDA availability | True |



## PyTorch Installation



Install the CUDA 11.8 build using the official PyTorch package index:



`python -m pip install torch==2.7.1 torchvision==0.22.1 --index-url https://download.pytorch.org/whl/cu118`



Review the remaining dependencies in requirements.txt and the recorded environment snapshots before installation.



## Validation



- Python script syntax validation: 9 scripts passed.

- Jupyter Notebook JSON validation: 10 notebooks passed.

- Notebook code cell syntax validation: 47 cells passed.

- CUDA availability: passed.

- Current environment dependency consistency: passed.



## Reproducibility Limitations



The original experimental environment is preserved in results/environment_freeze.txt.



The current environment is recorded separately in results/environment_current.txt.



Independent installation and full end-to-end reproduction have not yet been verified. The dependency specifications are based on the observed working environment and are not a certified portable lockfile.



Some experimental scripts require local path configuration and separately acquired datasets and pretrained model weights.
