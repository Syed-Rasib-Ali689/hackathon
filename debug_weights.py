
import torch
import torchvision.models as models
import torch.nn as nn
import os

def test_weights():
    weights_path = "models/tb_weights.pth"
    print(f"Checking weights at: {weights_path}")
    
    if not os.path.exists(weights_path):
        print("Weights file not found!")
        return

    device = torch.device("cpu") # Force CPU for testing
    
    try:
        print("Initializing DenseNet121...")
        model = models.densenet121(pretrained=True)
        num_ftrs = model.classifier.in_features
        model.classifier = nn.Linear(num_ftrs, 1)
        
        print("Loading state dict...")
        # Try loading with strict=False first to see what matches
        state_dict = torch.load(weights_path, map_location=device)
        
        # Check if keys match
        model_keys = set(model.state_dict().keys())
        loaded_keys = set(state_dict.keys())
        
        missing_keys = model_keys - loaded_keys
        unexpected_keys = loaded_keys - model_keys
        
        print(f"Missing keys: {len(missing_keys)}")
        if len(missing_keys) > 0:
            print(f"Example missing: {list(missing_keys)[:5]}")
            
        print(f"Unexpected keys: {len(unexpected_keys)}")
        if len(unexpected_keys) > 0:
            print(f"Example unexpected: {list(unexpected_keys)[:5]}")
            
        model.load_state_dict(state_dict, strict=True) # Try strict load
        print("Successfully loaded weights (strict=True)!")
        
    except Exception as e:
        print(f"Error loading weights: {e}")

if __name__ == "__main__":
    test_weights()
