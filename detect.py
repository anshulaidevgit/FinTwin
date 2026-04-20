import torch
from ultralytics import YOLO  # use plain ultralytics, not ultralyticsplus

# Fix PyTorch 2.6 restriction
_original_load = torch.load
def _patched_load(f, *args, **kwargs):
    kwargs["weights_only"] = False
    return _original_load(f, *args, **kwargs)
torch.load = _patched_load

# Load from local file
model = YOLO("model.pt")

source = "chart.png"
results = model.predict(source, save=True)

print("Done!")